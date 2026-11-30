# Smart RAG - E2 retriever study (1910 test functions, leave-CVE-out)

| Retriever | label agreement @1 | majority label @5 | any correct label @10 | same CWE @1 (vul-vul) | gold-line overlap @1 |
|---|---|---|---|---|---|
| tfidf | 58.8% | 60.3% | 99.1% | 11.2% (n=418) | 3.1% |
| minilm | 61.8% | 60.9% | 99.4% | 9.7% (n=597) | 3.6% |
| gte-small | 58.5% | 60.6% | 99.2% | 9.7% (n=558) | 3.1% |
| unixcoder | 65.1% | 65.7% | 99.4% | 7.4% (n=637) | 3.2% |

Chance for label agreement is 50% (balanced test set). Agreement by top-1 similarity quintile (lowest to highest):

- tfidf: [0.00-0.18] 50.3%, [0.18-0.23] 50.5%, [0.23-0.29] 58.1%, [0.29-0.38] 63.4%, [0.38-1.00] 72.0%
- minilm: [0.38-0.58] 51.8%, [0.58-0.65] 62.8%, [0.65-0.71] 59.4%, [0.71-0.77] 65.7%, [0.77-0.96] 69.1%
- gte-small: [0.83-0.87] 53.4%, [0.87-0.88] 53.4%, [0.88-0.90] 57.6%, [0.90-0.91] 57.3%, [0.91-0.99] 70.9%
- unixcoder: [0.38-0.58] 61.0%, [0.58-0.66] 65.2%, [0.66-0.72] 64.7%, [0.72-0.77] 64.4%, [0.77-0.95] 70.2%