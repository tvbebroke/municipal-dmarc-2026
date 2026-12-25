# Fake emails sent in the name of town halls

A scammer can send an email that shows a town hall's exact address. A free public setting, DMARC, lets the town ask mail services to block it. This study counts who asks for that: 60,607 municipal domains in 28 European countries, and 16,614 French town halls by email address. Measured on 25 December 2026.

- Paper in English: [liaison-2026-en.pdf](liaison-2026-en.pdf)
- Étude en français : [liaison-2026-fr.pdf](liaison-2026-fr.pdf)

Working paper, version 1. It has not been peer reviewed. Figures can be quoted with the source: Paul Bernabeu, Liaison, December 2026. Corrections: studio@liaison.vision.

| | Measured | Ask for fakes to be blocked |
|---|---|---|
| Towns in 28 European countries (website domain) | 60,607 | 22.4% |
| French town halls (email domain) | 16,614 | 27.0% |
| French town halls reporting to one of five shared public IT bodies | 799 | 99.1% |

## What is here

- `totals/`: results by country, by activity and for the shared bodies.
- `code/`: everything used to read the public records and calculate the results.

## What is left out, and why

Lists of domains and names of towns are not published, because they would help scammers choose. Figures by French département are given in bands in the paper. One of them is held back until the public body concerned has been told.

## Run it again

Python 3 with `dnspython` and `httpx[http2]`. The paper needs `reportlab` and a Mac, for its font. Create `code/data`, `code/out`, `code/europe/data` and `code/europe/out`. Only public DNS records and open lists are read. No email is sent and no town's website is opened.

1. France: `collect.py`, then the INSEE stock file of legal units on standard input to `sirene.py`. Write the unique domains to `data/domains.txt`, then `scan.py 0 4` to `scan.py 3 4`, `analyse.py`, `shared_bodies.py`.
2. Europe, in `code/europe`: the [Public Suffix List](https://publicsuffix.org) saved as `data/psl.dat`, then `collect_eu.py`, `scan_eu.py 0 4` to `3 4`, `retry_eu.py 0 4` to `3 4`, `analyse_eu.py`, `popall.py`, `paper_stats.py`, `typed_figures.py`.
3. Second readings: `recheck_fr.py` and `europe/recheck.py`. Other choices of definition: `europe/checks.py`.

An AI model (Claude, by Anthropic) was used to write the code and to draft the paper.
