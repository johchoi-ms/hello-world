# hello-world
first project

I edited the README file

## HTML Analysis Script
A Python utility `analyze_html.py` extracts structured data (title, meta tags, headings, links, basic word statistics) from a local HTML file and can optionally ask OpenAI for concise insights.

### Setup
1. (Optional) Create and activate a virtual environment.
2. Install dependencies:

```
pip install -r requirements.txt
```

3. (Optional for AI insights) Set your OpenAI API key in the environment:

PowerShell:
```
$env:OPENAI_API_KEY = "sk-...yourkey..."
```

### Usage
Basic structured summary only (skips OpenAI):
```
python analyze_html.py index.html --no-openai
```

Structured summary + AI insights:
```
python analyze_html.py index.html
```

JSON only (machine-friendly, no extra text):
```
python analyze_html.py index.html --json-only
```

Specify a different model:
```
python analyze_html.py index.html --model gpt-4.1-mini
```

### Output
- A JSON block with extracted data
- If enabled, an AI-generated insight section with page purpose, content gaps, SEO/accessibility suggestions, and potential next features.

### Extending
Ideas for enhancement:
- Extract images (alt text, dimensions)
- Detect inline vs external styles/scripts
- Compute readability scores
- Export to CSV / Markdown report
- Batch process a directory of HTML files

Contributions welcome.