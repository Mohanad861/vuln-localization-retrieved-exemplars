# Retriever selection (training data only)

| Retriever | training label agreement @1 |
|---|---|
| minilm | 58.8% |
| gte-small | 57.9% |
| unixcoder | 59.4% |

Rule (fixed in advance): highest agreement; if within 1.0 point of gte-small, keep gte-small.
**Selected retriever for all later steps: unixcoder**