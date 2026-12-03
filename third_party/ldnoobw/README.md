# List of Dirty, Naughty, Obscene, and Otherwise Bad Words

The word lists in this folder are from the
[List of Dirty, Naughty, Obscene, and Otherwise Bad Words](https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words)
(LDNOOBW), by Shutterstock and its contributors, as published at commit
`5faf2ba42d7b1c0977169ec3611df25a3c08eb13`. They're licensed under the
[Creative Commons Attribution 4.0 International License](LICENSE) (CC BY 4.0), and are kept here unchanged.

Hoard uses some of their entries to mark a product for adults (18+) by its tags or its name (`hoard/adult.py`).
`scripts/build_adult_words.py` chooses those entries and writes them to `hoard/adult_words.py`, the only part Hoard
ships, with the license as `hoard/ldnoobw-LICENSE.txt`. The script leaves out:

- in English, Japanese, Korean and Chinese, each entry that doesn't say a product is for adults on its own: swearing,
  insults, slurs, drugs and violence, and words a product's name uses for something else (a size, a colour, clothing,
  a fashion, a body shape, an animal, a food, an everyday word);
- in the other languages, everything but whole tags of 5 letters or more, and everyday words among those.

That choice is Hoard's change to the lists. To take a newer version, replace the files here with it, update `COMMIT` in
the script, read the new entries, and run `python3 scripts/build_adult_words.py --write`.
