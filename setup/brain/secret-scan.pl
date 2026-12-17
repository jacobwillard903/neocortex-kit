#!/usr/bin/perl
# NeoCortex credential masker and scanner. The memory pieces run it before they write anything
# that came from a chat: the session exporter (export-session.py) and the distiller (distill.py).
#
# Usage:  /usr/bin/perl secret-scan.pl [--diff] [--report | --tsv | --mask[=TEXT]]  < input
#
#   input          plain text, one line at a time (the default). With --diff the
#                  input is a unified diff: only ADDED lines (+) are scanned and
#                  '+++ b/<file>' headers name the file.
#   --report       (default) each hit on STDERR (file, pattern, masked line cut at
#                  220 chars) plus a REFUSED trailer. Exit 1 when anything hit, 0 when clean.
#   --tsv          each hit on STDOUT as  file <TAB> pattern <TAB> masked line. Exit 1 / 0.
#   --mask[=TEXT]  a filter: EVERY input line is copied to STDOUT with each
#                  detected value replaced by TEXT (default ********), nothing
#                  truncated, exit 0. This is what a writer runs its text through
#                  before touching disk.
#   CREDGUARD_DEBUG=1  also print the raw offending word to STDERR (never paste it anywhere).
#
# Exit 2 on a usage error. No CPAN: /usr/bin/perl as every Mac ships it.
#
# A line is skipped (allow-listed) when it mentions Keychain / REDACTED /
# placeholder / example / xxxx / *** or contains a '<' (HTML, JSX, <placeholder>
# forms) or a diff header. A masked line says "redacted", so a scrubbed line never
# trips the scanner again.
#
# Two kinds of check:
#   1. key SHAPES anywhere on the line: sk-ant-..., sk-..., AKIA..., ghp_...,
#      github_pat..., xox?-..., -----BEGIN ... PRIVATE KEY, a JWT (eyJ...eyJ),
#      and uppercase PIN / passcode followed within 60 chars by 4-8 digits
#      (not a year, not a phone/date/version tail, not a port number).
#   2. a KEYWORD (password, passwd, passcode, secret, api key, token, bearer)
#      followed within the next 12 words by a secret-shaped value: 6+ chars
#      carrying a digit or a symbol (or 4-8 digits wrapped in quotes/parens),
#      that is not code (process.env.X, fn(...), obj?.prop, key:$var), a
#      number / date / time / phone / version / ratio, a host:port, a path, a
#      file:line range, a filename, an email, a git short sha, a "24-character"
#      compound, a year, a CONSTANT_NAME, a Brand3Name, or a common tech token.
#      Lines over 2000 chars (JSON blobs of source code) get check 1 only.
#
# Why it exists: chat transcripts carry passwords in plain prose ("the password
# is Xxxx2005!"), and a distiller that copies facts out of them copies those too.
# It was tuned on real leaks, which were PROSE, for example "password Xxxxxxx23",
# "(password !Xxxx2022)", "the same 4-digit value (NNNN)", never "password: x",
# which is why check 2 scans a window of words instead of requiring a colon.
#
# Secrets are never printed: the value is masked.
use strict; use warnings;

my ($diff, $mode, $mask) = (0, 'report', '********');
for my $arg (@ARGV) {
  if    ($arg eq '--diff')          { $diff = 1 }
  elsif ($arg eq '--plain')         { $diff = 0 }
  elsif ($arg eq '--report')        { $mode = 'report' }
  elsif ($arg eq '--tsv')           { $mode = 'tsv' }
  elsif ($arg eq '--mask')          { $mode = 'mask' }
  elsif ($arg =~ /^--mask=(.*)$/s)  { $mode = 'mask'; $mask = $1 }
  else { print STDERR "secret-scan.pl: unknown option $arg\n"; exit 2 }
}

my $allow = qr/keychain|<|redacted|placeholder|example|xxxx|\*\*\*|--- a\/|\+\+\+ b\//i;
my $debug = $ENV{CREDGUARD_DEBUG} ? 1 : 0;

# Key shapes: [label, regex]. Group 1 = prefix to keep, group 2 = value to mask.
# Literal token prefixes are written so this file itself does not trip them
# (e.g. github_pat[_]).
my @shape = (
  ['Anthropic API key (sk-ant-...)',            qr/()(sk-ant-[A-Za-z0-9_-]{20,})/],
  ['OpenAI-style API key (sk-...)',             qr/()(sk-[A-Za-z0-9]{32,})/],
  ['AWS access key id (AKIA...)',               qr/()(AKIA[0-9A-Z]{16})/],
  ['GitHub token (ghp_...)',                    qr/()(ghp_[A-Za-z0-9]{36})/],
  ['GitHub fine-grained token (github_pat...)', qr/()(github_pat[_][A-Za-z0-9_]*)/],
  ['Slack token (xox?-...)',                    qr/()(xox[abp]-[A-Za-z0-9-]*)/],
  ['private key block',                         qr/()(-----BEGIN [A-Z ]*PRIVATE KEY)/],
  ['JWT (eyJ....eyJ...)',                       qr/()(eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_.-]*)/],
  # uppercase PIN (or passcode) then 4-8 digits within 60 chars; (?!-) keeps
  # 2026-08 style dates out; the lookbehind keeps the tail of a phone number /
  # date / version / :port out; years are not PINs; "port NNNN" is checked below.
  ['PIN/passcode followed by 4-8 digits',       qr/(\b(?:PIN|passcode)\b[^\n]{0,60}?\b)(?<![-.\/:#\$\d])(?!(?:19|20)\d\d\b)([0-9]{4,8})\b(?!-)/],
);
my $kw  = qr/(?:password|passwd|passcode|secret|api[_ -]?key|token|bearer)s?/i;
my $any = join '|', $kw, map { $_->[1] } @shape;
$any = qr/$any/;

# Keyword check: what a word after the keyword must look like to count...
my $secrety   = qr/[0-9!#\$%^&*+=?~]/;                                            # a real secret nearly always carries one of these
# ...and what gets it excused.
my $codeish   = qr/^(?:[A-Za-z_\$][\w\$]*(?:\??\.[A-Za-z_\$][\w\$]*)+|[A-Za-z_\$][\w\$.?]*[\(\[].*)$/;   # obj.prop, a?.b, process.env.X, fn(...), a[...]
my $varref    = qr/[:=]\$[A-Za-z_{(]/;                                            # query:$q   key=$VAR
my $numbery   = qr/^\d[\d,.\-\/:T+>]*[a-z%]{0,3}$/i;                              # 200,000  12.5%  2026-08-30T05:12Z  555-010-4477  1.2.3  16MB  5.10->6.56:1
my $numword   = qr/^\d+-[a-z]+(?:-[a-z]+)*$/i;                                    # 24-character  10-failed-attempt  4-digit
my $pathy     = qr{/|\.[a-z]{1,5}(?::\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*)?$}i;            # any path or URL, file.md, file.md:15, route.ts:73-74,80
my $lineref   = qr/^[A-Za-z]?:\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*$/;           # :81-89  R:547-557 (a line range; wizard:463-516 is still checked)
my $hostport  = qr/^[A-Za-z][\w.-]*:\d{2,5}$/;                                    # localhost:3011
my $emaily    = qr/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i;
my $shortsha  = qr/^[0-9a-f]{7,8}$/;
my $year      = qr/^(?:19|20)\d\d$/;
my $constant  = qr/^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+$/;                               # N8N_WEBHOOK_SECRET (a name, not a value)
my $brandy    = qr/^[A-Z][a-z]+\d[A-Z][a-z]+$/;                                   # Web3Forms, Auth0Client (CamelCase around one digit; Sw0rdfish is NOT this)
my $techy     = qr/^(?:base64|sha256|sha512|sha1|md5|utf-?8|http2|ipv[46]|es20\d\d|x86_64|oauth2|gpt-[\w.-]+|claude-[\w.-]+|o[134]-[\w.-]+)$/i;
my $punct1    = qr/^[\$#+\/\\@.\-~]/;                                             # money, ids, phones, paths, handles, flags, ~approx

my ($file, $n) = ($diff ? '(unknown file)' : '(stdin)', 0);
while (my $line = <STDIN>) {
  my $nl = chomp($line) ? "\n" : '';                            # --mask gives the line back with the ending it had
  my ($prefix, $body) = ('', $line);
  if ($diff) {
    if ($line =~ m{^\+\+\+ (?:"?b/)?(.*?)"?$}) { $file = $1; print $line, $nl if $mode eq 'mask'; next; }
    if (substr($line, 0, 1) ne '+') { print $line, $nl if $mode eq 'mask'; next; }
    $prefix = '+';
    $body = substr($line, 1);
  }
  if ($body =~ $allow || $body !~ $any) { print $line, $nl if $mode eq 'mask'; next; }

  my ($label, $secret);
  for my $p (@shape) {
    next unless $body =~ $p->[1];
    my ($val, $at) = ($2, $-[2]);                                # grab these before any other regex runs
    if (index($p->[0], 'PIN') == 0) {                            # "PIN ... port 3022": a port, not a PIN
      my $from = $at > 30 ? $at - 30 : 0;
      next if substr($body, $from, $at - $from) =~ /\bports?\b/i;
    }
    ($label, $secret) = ($p->[0], $val); last;
  }
  if (!defined $label && length($body) <= 2000) {
    KW: while ($body =~ /$kw/g) {
      my $rest = substr($body, pos($body));
      $rest =~ s/^\s*[:=]+//;                                    # strip a leading colon or equals sign
      my $i = 0;
      for my $t (split /\s+/, $rest) {
        next if $t eq '';
        last if ++$i > 12;
        (my $v = $t) =~ s/^[:=]+//;
        $v =~ s/^['"`(\[{)\]}*_]+//;
        $v =~ s/(?:\\[nrt])+$//;                                 # code quoted inside JSON: "token: string;\n"
        1 while $v =~ s/(?:['"`)\]},;:*_?]+|\.)$//;              # closing quotes, brackets, emphasis, sentence end
        if (length($v) < 6) {                                    # short: only a quoted/parenthesised 4-8 digit PIN counts
          my $wrapped = ($t =~ /^['"`(\[]/ && $t =~ /['"`)\]][,.;:]*$/);
          next unless $wrapped && $v =~ /^\d{4,8}$/ && $v !~ $year;
        } else {
          next if $v !~ $secrety;
          (my $c = $v) =~ s/^!+//;                               # !isDemoMode(...) is code; !Gotmilk-style values are not
          next if $c =~ $codeish || $v =~ $varref  || $v =~ $numbery || $v =~ $numword || $v =~ $pathy
               || $v =~ $hostport || $v =~ $lineref || $v =~ $emaily || $v =~ $shortsha || $v =~ $year   || $v =~ $constant
               || $v =~ $brandy  || $v =~ $techy   || $v =~ $punct1;
        }
        ($label, $secret) = ('password/secret/api key/token followed by a secret-shaped value', $v);
        last KW;
      }
    }
  }
  if (!defined $label) { print $line, $nl if $mode eq 'mask'; next; }

  $n++;
  my $masked = $body;
  for my $q (@shape) { my $r = $q->[1]; $masked =~ s/$r/$1 . $mask/ge; }
  $masked =~ s/\Q$secret\E/$mask/g if defined $secret && length $secret;
  if ($mode eq 'mask') { print $prefix, $masked, $nl; next; }
  $masked = substr($masked, 0, 220) . ' ...' if length($masked) > 220;
  if ($mode eq 'tsv') {
    $masked =~ s/\t/ /g;
    print "$file\t$label\t$masked\n";
  } else {
    print STDERR "  $file\n    pattern: $label\n    line:    $masked\n";
  }
  print STDERR "    DEBUG raw word: $secret\n" if $debug && defined $secret;
}
if ($n && $mode eq 'report') {
  print STDERR "\ncredential guard: REFUSED - $n added line(s) above look like a credential.\n";
  print STDERR "Two ways out:\n";
  print STDERR "  1. fix the line: keep the value in a password manager or the Keychain and write its name in the file instead;\n";
  print STDERR "  2. if it is truly not a secret, it may stay.\n";
}
exit($mode eq 'mask' ? 0 : ($n ? 1 : 0));
