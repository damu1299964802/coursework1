# XJCO3011 Search Engine Tool

Python command-line search engine for COMP/XJCO3011 Coursework 2. The tool crawls [quotes.toscrape.com](https://quotes.toscrape.com/), builds an inverted index, saves it to disk, and lets users inspect or search the index from a shell.

## Project Structure

```text
src/
  crawler.py
  indexer.py
  search.py
  main.py
tests/
  test_crawler.py
  test_indexer.py
  test_search.py
data/
  index.json
requirements.txt
README.md
```

## Design Overview

- `crawler.py` uses `requests` and `BeautifulSoup` to crawl pages on the target website. It enforces a politeness window of at least 6 seconds between successive requests. If a local Python/SSL setup cannot connect to the HTTPS endpoint, the crawler reports the issue and retries the same page over HTTP.
- `indexer.py` tokenizes page text case-insensitively and builds an inverted index. Each word maps to page postings that store frequency and word positions.
- `search.py` evaluates single-word and multi-word queries. Multi-word queries return pages containing every query term and rank them by combined term frequency.
- `main.py` provides the command-line shell required by the coursework: `build`, `load`, `print`, and `find`.

## Installation

Use Python 3.11 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

On macOS/Linux, activate the environment with:

```bash
source .venv/bin/activate
```

## Usage

Start the interactive shell:

```bash
python -m src.main
```

Then run the required commands:

```text
> build
> load
> print nonsense
> find indifference
> find good friends
```

You can also run one command directly, which is useful for testing and video demonstration:

```bash
python -m src.main build
python -m src.main load
python -m src.main print good
python -m src.main find good friends
```

The `build` command crawls the website and saves the compiled index to `data/index.json`. Because of the required politeness window, a full build takes about one minute.

If your local Python/SSL setup prints an HTTPS warning, the crawler will retry over HTTP automatically. You can also start directly with the HTTP endpoint:

```bash
python -m src.main --base-url http://quotes.toscrape.com/ build
```

## Testing

Run the test suite with:

```bash
python -m pytest
```

The tests cover:

- crawler pagination, same-site filtering, and politeness waiting
- tokenization, frequency statistics, positions, saving, and loading
- single and multi-word search behavior, ranking, empty queries, and missing terms

## Dependencies

- `requests` for HTTP requests
- `beautifulsoup4` for HTML parsing
- `pytest` for automated testing

## GenAI Declaration Note

This project was developed with assistance from OpenAI Codex/ChatGPT. The full AI usage process, including how AI supported development, where its suggestions were checked or adjusted, and how the final code was verified, is demonstrated and critically discussed in the required coursework video.
