# Smith, Lyle & Moore Hunt #2: Glimmer (0.031777 BTC, [SOLVED])

Solved on 2026-10-22. The escrow was swept that day (block 972,547,
[tx `82327545`](https://mempool.space/tx/8232754516a50aa917984fbe147431675ead1306cfb2597a0e0b21670a495c44)),
3,176,780 sats to `1NJ37J3MtrBt9VdxHUTVbwusYB4VuLaCk9`. Reported in
[issue #50](https://github.com/floflo777/open-crypto-puzzles/issues/50) by cinclancr and
[issue #51](https://github.com/floflo777/open-crypto-puzzles/issues/51) by gpt4omni; the solver
write-up was posted in issue #51 by doyoindah7. I reproduced the published words and passphrase
against the escrow, see [Solution](#solution).

My own framing below was wrong on the main point: it puts all 12 words and the passphrase
behind the three riddle locks. The write-up reads 11 words off the three East bottle pages,
takes the 12th from the hunt's refrain and the passphrase from two hidden pages. The research
is kept as it stood.

The band Smith, Lyle & Moore funded a second treasure hunt on their Wix site on 2022-07-29,
after a first hunt a reader solved and swept. The site is a roughly 70-page maze of
password-gated pages; an image's EXIF data opens a compass page revealing four branches.
Three branches end in a page whose password is an author-written riddle answer, not a
decoded cipher; the fourth is a decorative dead end. All 12 BIP39 words and a passphrase
needed to sweep the wallet sit behind those three pages. I hold every password up to each
lock and tested about 5,000 candidate answers with no hit. The published account xpub
confirms the wallet and derivation path; what is missing is the riddle answers, not the
cryptography.

## At a glance

| | |
|---|---|
| Author | Smith, Lyle & Moore (band); site credited to Thom Miles Royle, [smithlylemoore.com](https://www.smithlylemoore.com/treasure-hunt) |
| Published | 2022-07-29, [smithlylemoore.com/treasure-hunt](https://www.smithlylemoore.com/treasure-hunt) |
| Prize | 0.031777 BTC (about $2,002 at BTC = $63,000, 2026-08-16) |
| Chain | bitcoin |
| Escrow | `bc1q0akdjvrc2csau2n3gyxa3xcq0fss852x997m9y` ([mempool.space](https://mempool.space/address/bc1q0akdjvrc2csau2n3gyxa3xcq0fss852x997m9y)) |
| Last on-chain check | 2026-12-11: swept on 2026-10-22 (3,177,700 sats received 2022-07-29, all spent) |
| Status | SOLVED |
| Puzzle type | bip39-seed, password-pages, web-tree |
| Target format | BIP39 12 words, English wordlist, plus a passphrase, BIP84 `m/84'/0'/0'/0/0`, P2WPKH |
| Certified oracle | yes: `tools/oracle.py --selftest` (certified against the published account xpub, whose m/0/0 P2WPKH address equals the escrow; see "Certified against" for the scope this does and does not cover) |
| What remains | the exact riddle answers for 3 password-gated pages; an insight problem, not a compute problem |
| Series | none (a first hunt on the same site, "Born to Be Wild", was solved and swept by another reader years ago; I use its known solution only as a template, see Mechanism) |

## The puzzle as published

The band's Wix site carries a `/treasure-hunt` page whose opening line reads "I Be The Ruler
of the Seven Seas". An image on that page carries EXIF GPS coordinates; entering the latitude
and then the longitude as consecutive page passwords opens a compass page that displays four
branch passwords in clear text: `north64`, `south64`, `east64`, and `west64`. Past that point
the site frames the hunt as a branching structure where some paths lead nowhere and others
lead to the treasure.

Three branches (West, East, South) each end on one password-gated page whose full riddle
text I quote in [clues/author-posts.md](clues/author-posts.md): a pirate-themed riddle naming
Blackbeard, Napster's Shawn Fanning, Metallica's Lars Ulrich, Silk Road's Ross Ulbricht, and
Pirate Bay's Gottfrid Svartholm and Fredrik Neij (West); a deep-sea narcosis riddle asking
"is this the end?" (East); and a page titled "Name 6" asking for the sixth Gilligan's Island
castaway, reached after naming the other five in sequence (South). The fourth branch, North,
ends on a static "coming soon" page.

The band's earlier hunt, "Born to Be Wild" (2021, an Apollo/moon theme on the same site), was
solved and swept by a reader; no write-up of that solution or of this second hunt exists that
I have found, beyond a 2024-08-23 stacker.news post flagging this hunt as still unsolved.

## What is understood

### Mechanism

The published wallet is a standard BIP39 seed with a passphrase, derived along BIP84 to a
P2WPKH address. The 12 words and the passphrase are scattered as fragments behind the three
locked pages; I have not recovered any of them. Every page reachable without opening one of
the three locks has been read directly and carries none of the 12 words (full channel map in
[analysis/mechanism.md](analysis/mechanism.md)).

![The site as a tree: a shared entry chain fanning into 4 branches, colored by whether each page is open, a confirmed dead end, or a locked insight gate](images/02-structure-branches.svg)
*Figure 1. The full page-chain structure reached from the entry page, by branch and state (source: data/site-structure.csv, script tools/fig_structure.py), 2026-08-16.*

### Derivation and oracle

```
python3 tools/oracle.py --selftest                      # must print SELFTEST OK
python3 tools/oracle.py "w1 w2 ... w12"                  # empty passphrase
python3 tools/oracle.py "w1 w2 ... w12" "passphrase"     # with passphrase
python3 tools/oracle.py --stdin                          # "mnemonic:passphrase" per line
```

A candidate mnemonic is validated against the BIP39 checksum, turned into a seed with the
given passphrase, and walked down the standard BIP32/44/49/84 account paths. A match is
reported if the resulting account extended public key equals the author's published xpub, or
if the resulting `.../0/0` P2WPKH address equals the escrow. `MATCH ... address=... WIF=...`
on a hit, `NO MATCH` otherwise, exit code 0 or 1. On a match, the WIF sweeps directly to my
own wallet, `bc1qax0hsnwnxl7393awtc3hsy0ftm6tg4tyk2nfja` ([mempool.space](https://mempool.space/address/bc1qax0hsnwnxl7393awtc3hsy0ftm6tg4tyk2nfja)).

### Certified against

The author published the wallet's account xpub,
`xpub6CpNc58zqQvNGPHDGGTr68wgrmtfFDBWRuSDAxoDdrCE1iRAaZtyAD5T9uCJ3ELUYKCkx8Jkind2kwoR3Uxmg1ycQ6DWyGxZBMFvQqhNqVC`,
directly on the puzzle site. `tools/oracle.py --selftest` reproduces that its `m/0/0` address
in P2WPKH form equals the escrow, and separately confirms that a known-wrong mnemonic (the
public BIP39 test vector "abandon...about") produces `NO MATCH`, so the harness both accepts
and rejects correctly. Reproduced 2026-08-16.

This certifies the BIP32-derivation and P2WPKH-encoding half of the pipeline. It does not
certify the BIP39-mnemonic-to-seed half end to end, because no 12-word mnemonic that actually
reproduces this xpub is known to me: 0 of 12 words are held. A `NO MATCH` from this oracle is
trustworthy math; it is not evidence about whether a given set of words is the right set.

### Established facts

1. The escrow is funded and unspent: 3,177,700 sats received in 1 transaction on 2022-07-29,
   0 spent, confirmed via [mempool.space](https://mempool.space/address/bc1q0akdjvrc2csau2n3gyxa3xcq0fss852x997m9y) on 2026-08-16.
2. The published account xpub's `m/0/0` address, encoded as P2WPKH, equals the escrow
   (`tools/oracle.py --selftest`).
3. Page passwords on this site are case sensitive: the known-good passwords `Gilligan` and
   `Ginger` succeed only in Title Case and fail in both lowercase and all caps.
4. The North branch carries 0 of the 12 words: every page on it was read directly and ends
   on a static page with no further content.
5. The West and East locks require lowercase, single-token passwords with no digits, matching
   every other password already known on those branches. The South lock requires a Title
   Case single token, matching the naming pattern of the five prior South pages.
6. No numeric suffix appears in any password I have opened that is not directly visible in an
   image on that same page.
7. The site's password gate is enforced server side: the page body is not served to a normal
   browser before the correct password is entered, confirmed by direct inspection.

## What has been tested

Full ledger in [analysis/tested.md](analysis/tested.md). Summary:

| Hypothesis | Space | Method | Result | Witness | Date |
|---|---|---|---|---|---|
| West lock: a single word connects the riddle's named pirates | about 2,100 candidates, overwhelmingly lowercase | direct page-password submission | 0 match | uncertified: no known-good candidate for this locked page | 2026-07-25 |
| East lock: a diving/pop-culture term answers "is this the end?" | about 2,030 candidates | direct page-password submission | 0 match | uncertified: no known-good candidate for this locked page | 2026-07-25 |
| South lock: the sixth Gilligan's Island castaway, full show canon | about 775 candidates, Title Case | direct page-password submission | 0 match, canon exhausted | uncertified: no known-good candidate for this locked page | 2026-07-25 |
| Puzzle-wide lowercase password rule | 2 known passwords retested in 3 case forms each | direct page-password submission on open gates | refuted: only Title Case succeeds | yes: both known-good passwords reproduced | 2026-07-25 |
| Cover-art trailer-byte channel (word 1) | 1,585 images | byte scan after EOF, same method that finds the real payload on the solved Hunt #1 cover | 0 match on Hunt #2 material | yes: positive control on the Hunt #1 cover | 2026-07-14 |
| Audio steganography on the public master | 1 file, 4 techniques | Morse/reverse/LSB/spectrogram analysis | 0 match, no alternate mix found | uncertified | 2026-07-10 |

Cumulative across the 3 open locks: about 5,000 candidates, 0 hits, all uncertified per the
witness definition above (no known-good answer exists yet to prove full coverage of any one
lock's format).

## Open leads, ranked

1. **Retry the West lock in Title Case** (minutes). The lowercase-only assumption behind
   about 1,560 of the West candidates is refuted; the same candidate list has not been
   meaningfully retried in Title Case. Confirmed if any candidate opens the page.
2. **Retry the East lock on the exact "does not end here" film line** (minutes). The East
   riddle chain is a confirmed Gandalf reference (`youshallpass47` on an earlier page); the
   exact wording of Pippin's line to Gandalf after his fall has not been tried, only near
   variants (`gandalfthewhite`, `mithrandir`, `flyyoufools`, `theturnofthetide`, `endno`).
3. **Reverse image search the `LifeFlashBeforeEyes.mp4` clip stills on the East branch**
   (hours). If any still frame is identifiable, its source title is a strong East candidate.
4. **A fresh reading of the South lock's own pun** (needs new information). Opening `b3vye`
   unlocks the entire downstream South chain in one step, but the full Gilligan's Island canon
   is exhausted; the likely answer is an off-canon play on the page's own slug,
   `havingfunwiththeurl-ilovedthisshowasakid`, in the same deliberate-detail style the author
   used on the West riddle ("unbridaled").

Full notes: [analysis/leads.md](analysis/leads.md).

## Solution

```
when you depart find mystery discover music need love fortune safe sea
passphrase: immortal
path: m/84'/0'/0'/0/0
```

`python3 tools/oracle.py "<the 12 words>" "immortal"` prints `MATCH`: the account xpub equals
the published xpub and the address equals the escrow. Reproduced 2026-12-11; the same words
with a different passphrase print `NO MATCH`. The phrase fails the BIP39 checksum, so any
search that filtered on the checksum would have dropped it.

The route, as told in the
[write-up](https://github.com/user-attachments/files/33898362/WRITEUP_PUBLIC_STORY_EN.md)
(it credits a team it names Hunter, Zippy and Nemo, plus a human coordinator). I have not
re-walked the pages, so everything in this list is the write-up's account, not mine:

- Words 1 to 11 come from the three East bottle pages. Bottle 1 gives five words
  (`when you depart find mystery`). Bottle 2 gives four, labeled 5 to 8
  (`discover music need love`); the labels are off by one and the words are really 6 to 9.
  Bottle 3 gives `10 = fortune, 11 = safe`.
- Word 12, `sea`, is taken from the hunt's refrain ("Amphitrite should take better care of
  the sea").
- The passphrase is not behind the "email us for the final step" prompt. Two hidden pages,
  `/vampire` and `/vampireb`, were created about 80 seconds after the `/glimmer` page and
  preview an unreleased song, Vampire. Hunt #1 used the same pattern (a preview lyric, "when
  final stars explode", for the password `supernova`); here the lyric "I never changed, lost
  in time while everyone grew old" gives `immortal`.

What I can check without the pages is the result, and it holds. If the solver reads this and
wants a different credit line or a link to their own copy of the write-up, open an issue.

## Files in this folder

| Path | What it is |
|---|---|
| `clues/author-posts.md` | verbatim riddle text and entry-page quotes from the puzzle site, with links |
| `data/site-structure.csv` | the page chain per branch (page id, state), from direct site navigation |
| `analysis/mechanism.md` | the full 7-channel carrier map and branch-format rules |
| `analysis/tested.md` | the complete negatives ledger |
| `analysis/leads.md` | full notes behind the 4 ranked leads |
| `images/02-structure-branches.svg` | the site's branch structure, colored by state |
| `tools/oracle.py` | candidate checker (mnemonic plus passphrase against the escrow), certified |
| `tools/fig_structure.py` | generates images/02-structure-branches.svg from data/site-structure.csv |

## Sources

- Smith, Lyle & Moore, Treasure Hunt page, smithlylemoore.com, 2022-07-29: https://www.smithlylemoore.com/treasure-hunt
- "Bitcoin Treasure Hunt - 2021 (still unsolved)", stacker.news item 658645, @DrStacker, 2024-08-23: https://stacker.news/items/658645
- Solver write-up, "The Misnumbered Bottle and the Midnight Vampire", posted in issue #51, 2026-10-24: https://github.com/user-attachments/files/33898362/WRITEUP_PUBLIC_STORY_EN.md
- Escrow address, mempool.space: https://mempool.space/address/bc1q0akdjvrc2csau2n3gyxa3xcq0fss852x997m9y
- Escrow state read from a Bitcoin Core node, checked daily, writteninbitcoin.com: https://writteninbitcoin.com/en/puzzles/glimmer

Credits: @cinclancr (issue #50) and @gpt4omni (issue #51) for reporting the sweep, @doyoindah7 (issue #51) for posting the write-up. @Neopram (issue #48): the direct lock URLs, the exact South chain passwords and 31 lock negatives, recorded in `analysis/mechanism.md` and `analysis/tested.md` as contributed.
