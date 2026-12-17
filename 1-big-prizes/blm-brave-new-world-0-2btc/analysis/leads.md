# Open leads, ranked

## 1. Log the 3 already-launched btcrecover runs (minutes, free)

Runs 1 to 3 (499,000,000 raw candidates; 274,000,000 close-word and typo variants of the 4
refuted anchors; 880,000 candidates crossed with 50 thematic passphrases) were prepared and
launched against a pipeline whose own known-answer test passes, but the result of each run was
never written down. This is the fastest possible action: rerun each and record whether the
tool printed a match. Confirms: any match ends the puzzle. Kills: a clean run on all 3
confirms these particular candidate sets carry no signal, without spending new compute.

## 2. Re-derive the word inventory from the image itself, not from community claims (hours)

Every large campaign to date, including the 3.75-million-seed anchor-free sweep, still forces
a fixed pool of "obviously visible" words rather than a pool built by a fresh, systematic pass
over the full image. The high-resolution crops needed for this already exist; what has not
been done is a first-principles relisting of every candidate word on the collage, independent
of the word lists used in past runs (several of which trace back to the 2 unconfirmed Reddit
accounts). Confirms: a word not present in any prior candidate pool turns up and, combined with
the others, derives the target. Kills: a systematic relisting reproduces the same pool already
tested, closing this as a source of new candidates.

Contributed 2026-11-04: a clue-by-clue reading of the image, with crops and what each reading
was searched against, is in [Desalzes/bnw-0.2btc-analysis](https://github.com/Desalzes/bnw-0.2btc-analysis#the-clues). It ranks words
by visible hiding devices (tiny labels, case and colour changes) rather than by the community
pool, so it answers part of this lead; it does not close it.

## 3. Cross the rune transcription against the Russian-prose cipher key (closed 2026-11-04, contributed)

@Desalzes decoded all three inscriptions with one key, a one-to-one substitution over Russian
([readings](https://github.com/Desalzes/bnw-0.2btc-analysis#1-the-borders-the-address-and-the-rune-cipher)). A key rebuilt from the right
border and the dial strip alone predicted every group length of the held-out top rows
(reported). The decoded text reads coherently start to finish:

| Where | Plaintext | English |
|---|---|---|
| Right border | Здесь зашифрованы биткоины на чёрный день номер X | here are encrypted bitcoins for a rainy day, number X |
| Top border, 3 rows | Я надеюсь, что сюда будут присылать много биткоинов | I hope that many bitcoins will be sent here |
| Dial strip | СУММА ДВУХ ЧИСЕЛ | sum of two numbers |

"Чёрный день" is literally "black day". The glyph after "номер" (number) is a stave with one
diagonal, read as the rune Nauthiz, the 10th rune of the Elder Futhark, so "number 10"; it is the
one glyph not cross-checked. The channel names no seed word, but it states that bitcoins are
encrypted in the image, gives a number, and gives an arithmetic rule next to the dial.

Original note:


The 85-glyph positioned transcription of the geometric rune script (3 locations on the image)
was completed on 2026-08-02. The hypothesis that this script decodes as Russian-language prose
was developed earlier and independently. The two have never been directly cross-checked against
each other, because the positioned transcription did not exist until the later pass. Either the
decoded prose reads coherently start to finish, which would settle the rune channel as
non-seed-bearing with certainty rather than high confidence, or a mismatch would reopen the
cipher as a candidate word source. The image's pedestal and bottom band remain untranscribed, so
even a coherent result would not close the glyph inventory completely.

## 4. Settle BIP39 versus old-Electrum from a source, not from more derivation (needs new
information)

The format fork is the single choice that would cut the remaining search space roughly in half.
The puzzle author posted once, in 2020, and has not been heard from since; no known-answer
message signature exists. The only path I have not exhausted is a further pass over 2025 to
2026 Reddit and BitcoinTalk activity for any post that quotes or references a hint from the
author directly, as opposed to a poster's own guess.

## 5. Read the dial by its own instruction: 3 and 13 from the measured pointers (contributed, open)

@Desalzes. This uses the pointer positions measured in `tested.md` (Geometry measurements). TOWER at about 1.48
and MOON at about 0.54 are not stray fractions: each pointer sits at the midpoint between two numerals, TOWER
between 1 and 2, MOON between 12 and 1. The dial strip next to the pivot decodes as "СУММА ДВУХ ЧИСЕЛ", sum of
two numbers (lead 3). Adding the two numerals each labelled pointer sits between gives TOWER 1 + 2 = 3 and
MOON 12 + 1 = 13. That gives the old Reddit positions (tower at 3, moon at 13) a source in the image itself,
independent of the two accounts that were traced and retracted. It also answers the objection that a 12-position
dial has no position 13: 13 is a sum, which fits a 13-word Electrum seed or MOON as a 13th word or passphrase,
not a dial position.

Further measurements (2026-12-13), with controls:

- The third, shorter hand has no label. Extended along its painted centreline it crosses both Ms of СУММА in
  all six fitted lines; of 6,000 directions between 10 and 11, 8.98 percent do that by chance. A lettering scan
  found no faint third label. One reading: the unlabelled hand points to the instruction rather than to a word.
- The red hand's tail falls between 6 and 7, which also sums to 13. That is not a second confirmation: a
  straight pointer between 12 and 1 puts its tail there automatically.

What it does not do: it names no rule turning sums into slot numbers, and it does not say which two numbers the
instruction means. Shapes with tower at 3 and moon at 13 were searched heavily in the contributed campaigns
(`tested.md`) with no match, so these two positions are not enough on their own.

Confirms: a second, independent mark that makes the sums index word slots, or a found phrase with tower at 3
under a 13-word or moon-passphrase reading. Kills: a clearer original of the clock showing the pointers were not
placed at numeral midpoints, or the clock artwork it was copied from turning up with the pointers already there.

## 6. The clock time 2:27 from Brave New World, chapter 10 (contributed, open)

@Desalzes. The collage's yellow wording traces to chapter 10 of Aldous Huxley's *Brave New World*, which opens
with the clocks showing 2:27. As drawn, the hands show no real time. Turning all three hands together by about
120 degrees puts them within 1 degree of a real time in that minute. Searched: the 2:27 time in 36 written forms
on the 12 core words (BIP39 and 12-word Electrum), and with moon as the 13th Electrum word: no match
(uncertified; see `tested.md`).

Confirms: a mark that says to turn the hands, or a source clock with the same tall 11 and off-centre pivot
showing the hands' original setting. Kills: the clock's source art turning up with the hands already where they
are, which would make the 120 degree fit a coincidence.
