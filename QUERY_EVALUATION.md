# Query & Evaluation Tool

Interactively query your Qdrant vector database and evaluate embedding quality with test queries in multiple languages.

## Quick Start

### Interactive Mode

```bash
python query_embeddings.py
```

Then type your questions:
```
Query: Welche Rechte habe ich bei Verspätung?
Query: How do I buy a ticket?
Query: test  # Run automated test queries
Query: quit  # Exit
```

### Single Query

```bash
python query_embeddings.py --query "Fahrgastrechte bei Verspätung"
```

### Run Test Queries

```bash
python query_embeddings.py --test
```

This runs predefined test queries in German and English to evaluate embedding quality.

## Features

✅ **Interactive querying** - Type questions and get instant results
✅ **Multi-language support** - Test queries in German and English
✅ **Score visualization** - Color-coded relevance scores
✅ **Quality evaluation** - Automatic assessment of result quality
✅ **Keyword analysis** - Check if expected terms appear in results
✅ **Statistics** - View collection size and configuration
✅ **Flexible output** - Show snippets or full text

## Usage Examples

### Example 1: Interactive Session

```bash
python query_embeddings.py
```

```
============================================================
COLLECTION STATISTICS
============================================================
Collection: web_pages
Total chunks: 456
Embedding model: text-embedding-3-small
Embedding dimensions: 1536
============================================================

============================================================
INTERACTIVE QUERY MODE
============================================================

Enter your queries to search the vector database.
Type 'quit' or 'exit' to stop.
Type 'test' to run test queries.
============================================================

Query: Wie kann ich ein Ticket kaufen?

============================================================
Query: Wie kann ich ein Ticket kaufen?
============================================================

1. 🟢 EXCELLENT (Score: 0.8542)
   Title: Ticket kaufen | Westbahn
   URL: https://westbahn.at/ticketshop/ticket-buchen
   Snippet: Sie können Tickets online über unseren Ticketshop kaufen, in der App,
   oder an unseren Automaten...

2. 🟡 GOOD (Score: 0.7823)
   Title: Fahrplan | Westbahn
   URL: https://westbahn.at/fahrplan
   Snippet: Wählen Sie Ihre Verbindung und buchen Sie Ihr Ticket direkt online...

3. 🟡 GOOD (Score: 0.7156)
   Title: Tarife | Westbahn
   URL: https://westbahn.at/tarife
   Snippet: Unsere Ticketpreise variieren je nach Tarif...
```

### Example 2: Single Query

```bash
python query_embeddings.py --query "What are my rights if the train is delayed?"
```

### Example 3: Test Evaluation

```bash
python query_embeddings.py --test
```

This runs comprehensive tests:

**German Queries:**
- "Welche Rechte habe ich bei Verspätung?"
- "Wie kann ich ein Ticket kaufen?"
- "Fahrrad mitnehmen Westbahn"
- "Klimaticket Österreich gültig"

**English Queries:**
- "What are my rights if the train is delayed?"
- "How do I buy a ticket?"
- "Can I bring my bicycle on the train?"
- "Climate ticket Austria validity"

### Example 4: More Results

```bash
python query_embeddings.py --query "Verspätung" --limit 10
```

### Example 5: Show Full Text

```bash
python query_embeddings.py --query "Fahrgastrechte" --full-text
```

## Output Format

### Score Indicators

Results are color-coded by relevance:

- 🟢 **EXCELLENT** (≥0.8): Highly relevant match
- 🟡 **GOOD** (≥0.7): Relevant match
- 🟠 **FAIR** (≥0.6): Potentially relevant
- 🔴 **WEAK** (<0.6): Low relevance

### Evaluation Metrics

When running evaluations (`--test`), you'll see:

```
📊 Score Metrics:
   Average Score: 0.7856
   Best Score: 0.8542
   Worst Score: 0.7123

🔍 Keyword Analysis:
   ✅ 'verspätung' found in results: [1, 2]
   ✅ 'rechte' found in results: [1, 3]
   ❌ 'entschädigung' NOT found in any result

💡 Quality Assessment:
   ✅ Excellent top result - very relevant match
   ✅ Overall results are strong
```

## Use Cases

### 1. Content Validation

Verify that important content was ingested correctly:

```bash
python query_embeddings.py --query "Klimaticket" --limit 3
```

Check if all relevant pages about climate tickets appear.

### 2. Cross-Language Testing

Test if German content can be found with English queries:

```bash
# Search German content with English query
python query_embeddings.py --query "bicycle transport"
```

Expected: Should find German content about "Fahrradmitnahme"

### 3. Specific Topic Coverage

Check coverage of specific topics:

```bash
# Test FAQ coverage
python query_embeddings.py --query "häufige Fragen"

# Test pricing information
python query_embeddings.py --query "Ticketpreise"

# Test accessibility
python query_embeddings.py --query "Rollstuhl Barrierefreiheit"
```

### 4. Quality Benchmarking

Run test suite and save results:

```bash
python query_embeddings.py --test > evaluation_results.txt
```

Review the results to identify:
- Low-scoring queries that need better content
- Missing content that should be added
- Queries that return wrong results

### 5. User Query Simulation

Test real user queries:

```python
# Start interactive mode
python query_embeddings.py
```

Then try actual questions users might ask:
- "Wo ist der nächste Westshop?"
- "How much does a ticket cost?"
- "Kann ich mit Hund fahren?"
- "Verspätung Entschädigung beantragen"

## Interpreting Results

### Good Results

```
1. 🟢 EXCELLENT (Score: 0.8542)
   ✅ Top result has high relevance score
   ✅ URL matches expected topic
   ✅ Snippet contains query keywords
```

**Action**: Content is well-indexed ✅

### Fair Results

```
1. 🟠 FAIR (Score: 0.6542)
   ⚠️  Score is acceptable but not great
   ⚠️  Result is somewhat related
```

**Actions**:
- Refine query phrasing
- Check if content exists but poorly matched
- Consider improving content structure

### Poor Results

```
1. 🔴 WEAK (Score: 0.4123)
   ❌ Low relevance score
   ❌ Result doesn't match query intent
```

**Actions**:
- Content may be missing - needs to be added
- Chunking may be poor - check chunk sizes
- Embedding model may need adjustment

## Advanced Usage

### Custom Test Queries

Modify the test queries in `query_embeddings.py`:

```python
test_queries = {
    "German Queries": [
        {
            "query": "Ihre custom German query",
            "keywords": ["keyword1", "keyword2"],
            "description": "Description"
        },
        # Add more...
    ],
    "English Queries": [
        {
            "query": "Your custom English query",
            "keywords": ["keyword1", "keyword2"],
            "description": "Description"
        },
        # Add more...
    ]
}
```

### Programmatic Usage

Use the query tool in your own scripts:

```python
from query_embeddings import EmbeddingQueryTool

tool = EmbeddingQueryTool()

# Search
results = tool.search("Your query", limit=5)

# Evaluate
tool.evaluate_query(
    "Your query",
    expected_keywords=["keyword1", "keyword2"]
)

# Run tests
tool.run_test_queries()
```

### Compare Queries

```bash
# German query
python query_embeddings.py --query "Verspätung Rechte" --limit 5 > german_results.txt

# English equivalent
python query_embeddings.py --query "delay rights" --limit 5 > english_results.txt

# Compare results
diff german_results.txt english_results.txt
```

## Troubleshooting

### "No results found"

**Problem**: Query returns no results

**Solutions**:
1. Check collection has data: `python query_embeddings.py` (see statistics)
2. Verify content was ingested: Check Qdrant dashboard
3. Try simpler queries
4. Check if content exists in source pages

### Low relevance scores

**Problem**: All results have scores < 0.6

**Solutions**:
1. **Improve content**: Add more detailed information
2. **Better chunking**: Adjust chunk_size in config
3. **Query refinement**: Use more specific terms
4. **Language mismatch**: Query in same language as content

### Wrong results

**Problem**: Results don't match query intent

**Possible causes**:
1. **Ambiguous query**: Use more specific terms
2. **Missing content**: Content needs to be added
3. **Poor chunking**: Chunks may split important context

**Solutions**:
- Refine query: "ticket price" → "westbahn ticket price vienna"
- Add missing content to website
- Adjust chunk_size and chunk_overlap in config

### English query doesn't find German content

**Problem**: Cross-language search doesn't work well

**This is expected**: OpenAI embeddings support multiple languages, but:
- Best results come from matching languages
- Some semantic similarity works cross-language
- Consider translating queries or using multilingual models

**Solutions**:
- Ingest content in both languages
- Use language-specific embeddings
- Translate queries before searching

## Performance Tips

### Faster Queries

```python
# Use smaller limit for quick checks
python query_embeddings.py --query "test" --limit 3
```

### Batch Testing

Create a test script:

```bash
#!/bin/bash
# test_queries.sh

queries=(
    "Verspätung"
    "Ticket kaufen"
    "Fahrrad"
    "Klimaticket"
)

for query in "${queries[@]}"; do
    echo "Testing: $query"
    python query_embeddings.py --query "$query" --limit 3
    echo "---"
done
```

## Best Practices

### 1. Regular Testing

Run test queries after each ingestion:

```bash
# After ingesting new content
python main.py --file new_urls.txt

# Test quality
python query_embeddings.py --test
```

### 2. Diverse Test Queries

Include:
- ✅ Short queries ("Verspätung")
- ✅ Long questions ("Wie bekomme ich eine Entschädigung bei Verspätung?")
- ✅ Both languages (German and English)
- ✅ Topic variety (tickets, rights, services)

### 3. Baseline Scores

Track scores over time:

```bash
# Save baseline
python query_embeddings.py --test > baseline_scores.txt

# After changes
python query_embeddings.py --test > new_scores.txt

# Compare
diff baseline_scores.txt new_scores.txt
```

### 4. User-Driven Testing

Test with actual user queries:
- Check analytics for common searches
- Ask users what they couldn't find
- Test those specific queries

## Integration with RAG

This tool is perfect for evaluating RAG (Retrieval-Augmented Generation) systems:

```python
from query_embeddings import EmbeddingQueryTool
from openai import OpenAI

tool = EmbeddingQueryTool()
openai_client = OpenAI()

# User question
question = "Welche Rechte habe ich bei Verspätung?"

# 1. Retrieve relevant chunks
results = tool.search(question, limit=3)
context = "\n\n".join([r['text'] for r in results])

# 2. Generate answer with GPT
response = openai_client.chat.completions.create(
    model="gpt-4",
    messages=[
        {"role": "system", "content": "Answer based on the provided context."},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
    ]
)

answer = response.choices[0].message.content
print(f"Answer: {answer}")

# 3. Show sources
print("\nSources:")
for r in results:
    print(f"- {r['title']}: {r['url']}")
```

## Example Output

```
============================================================
COLLECTION STATISTICS
============================================================
Collection: web_pages
Total chunks: 456
Embedding model: text-embedding-3-small
Embedding dimensions: 1536
============================================================

============================================================
EVALUATION: Welche Rechte habe ich bei Verspätung?
============================================================

📊 Score Metrics:
   Average Score: 0.7856
   Best Score: 0.8542
   Worst Score: 0.7123

🔍 Keyword Analysis:
   ✅ 'verspätung' found in results: [1, 2, 3]
   ✅ 'rechte' found in results: [1, 2]
   ✅ 'entschädigung' found in results: [1]

💡 Quality Assessment:
   ✅ Excellent top result - very relevant match
   ✅ Overall results are strong

============================================================
Query: Welche Rechte habe ich bei Verspätung?
============================================================

1. 🟢 EXCELLENT (Score: 0.8542)
   Title: Fahrgastrechte » Westbahn
   URL: https://westbahn.at/fragen-antworten/faq/fahrgastrechte
   Snippet: Welche Rechte habe ich bei einer Verspätung der Westbahn?
   Ab einer Verspätung von 60 Minuten am Zielbahnhof hast du Anspruch
   auf eine finanzielle Entschädigung...

2. 🟡 GOOD (Score: 0.7923)
   Title: Entschädigungsbedingungen » Westbahn
   URL: https://westbahn.at/agb
   Snippet: Bei Verspätungen ab 60 Minuten erhalten Sie 25% des
   Fahrpreises zurück...

3. 🟡 GOOD (Score: 0.7123)
   Title: Verspätungsbestätigung » Westbahn
   URL: https://westbahn.at/verspaetungsbestaetigung
   Snippet: Laden Sie hier Ihre Verspätungsbestätigung herunter...

============================================================
```

## Summary

Use this tool to:
- ✅ Test embedding quality
- ✅ Validate content ingestion
- ✅ Evaluate cross-language search
- ✅ Identify content gaps
- ✅ Benchmark retrieval performance
- ✅ Debug RAG systems

Regular testing ensures your vector database provides high-quality search results for your users!
