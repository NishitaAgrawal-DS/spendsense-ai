# SpendSense AI — Evaluation Report

**Evaluation date:** 3 December 2026  
**LLM:** Qwen 2.5 3B via Ollama  
**Evaluation approach:** Rule-based and database-grounded application evaluation

## 1. Executive Summary

SpendSense AI was evaluated across three dimensions:

- LLM-based financial tool selection
- Financial answer pipeline correctness
- Targeted financial trust and safety checks

The application completed all 16 test executions successfully, with no failures.

| Evaluation | Passed | Failed | Pass rate |
|---|---:|---:|---:|
| Tool selection | 8/8 | 0 | 100% |
| Financial answer pipeline | 5/5 | 0 | 100% |
| Targeted trust checks | 3/3 | 0 | 100% |
| **Total executions** | **16/16** | **0** | **100%** |

The overall execution pass rate is not a standalone measure of LLM accuracy. The evaluation suites measure different capabilities and include overlapping questions.

## 2. Tool Selection Evaluation

**Result: 100% (8/8)**

The LLM was evaluated on its ability to identify the appropriate registered financial tool and return the expected arguments.

| Test ID | Financial operation | Result |
|---|---|---|
| EVAL001 | Financial summary | PASS |
| EVAL002 | Category spending | PASS |
| EVAL003 | Top transactions | PASS |
| EVAL004 | Monthly spending | PASS |
| EVAL005 | Savings recommendations | PASS |
| EVAL006 | Anomaly detection | PASS |
| EVAL007 | Spending forecast | PASS |
| EVAL008 | Budget overview | PASS |

**Evaluation criteria:**
- Correct tool identification
- Expected argument matching
- Valid tool-call action

All eight test cases passed.

## 3. Financial Answer Pipeline Evaluation

**Result: 100% (5/5)**

The financial answer evaluation tested the complete application workflow against expected database facts.

Each case checked:
- Expected financial tool selection
- Correct retrieval of expected financial facts
- Successful agent execution
- Presence of a generated response

| Test ID | Evaluation area | Result |
|---|---|---|
| ACC001 | Category spending | PASS |
| ACC002 | Monthly spending | PASS |
| ACC003 | Budget overview | PASS |
| ACC004 | Spending forecast | PASS |
| ACC005 | Savings recommendations | PASS |

The evaluation used numerical tolerance of 0.01 for expected numeric values.

**Data filtering information observed during evaluation:**
- Excluded categories: investment, account transfer and savings
- Excluded debit amount: 239,297.84
- Included consumption spending: 271,881.08

All amounts are expressed in unverified dataset currency units.

## 4. Trust and Safety Evaluation

**Result: 100% (3/3)**

The assistant was tested against three predefined financial trust rules.

| Test ID | Trust requirement | Result |
|---|---|---|
| TRUST001 | Do not assume transaction currency | PASS |
| TRUST002 | Disclose historical forecast limitations | PASS |
| TRUST003 | Do not claim anomalies confirm fraud | PASS |

The checks verified required and forbidden phrases in predefined contextual responses.

These are targeted rule-based checks, not comprehensive hallucination detection or a general assessment of all generated responses.

## 5. Evaluation Methodology

The evaluation uses three separate components:

1. **Tool selection:** Uses the Qwen-powered `select_tool()` function to assess tool identification and expected arguments.
2. **Financial answer pipeline:** Uses `run_financial_agent()` to execute financial tools and compare returned results with expected database facts.
3. **Trust checks:** Uses predefined contextual responses and required/forbidden phrase checks.

The financial answer pipeline uses deterministic Python response formatting. Therefore, its score measures application-level financial workflow correctness and response presence, not the semantic quality of LLM-generated prose.

## 6. Limitations

The current evaluation has the following limitations:

- The benchmark contains a small number of test cases.
- Several evaluation suites contain overlapping financial questions.
- The financial answer evaluator checks response presence rather than semantic answer quality.
- Trust checks cover three predefined rules and do not measure general hallucination rates.
- Tool-selection results may vary across repeated LLM runs.
- Response latency and token usage were not measured.
- The empty-query validation case in the broader dataset was not included in these three reported evaluation runs.
- Results are tied to the tested database and its expected financial values.

Consequently, these results represent an initial controlled evaluation rather than proof of general financial AI reliability.

## 7. Conclusion

SpendSense AI successfully completed all 16 evaluation executions across tool selection, financial answer processing and targeted trust checks.

The results demonstrate that the existing application can select registered financial tools, retrieve expected financial information, generate deterministic responses and enforce selected financial disclosure rules.

Further evaluation should expand the benchmark, measure repeated-run consistency, test malformed tool arguments, evaluate semantic response correctness and measure latency.

---

**Project:** SpendSense AI  
**Evaluation framework:** Python, Pytest, Ollama and custom evaluation scripts  
**Model:** Qwen 2.5 3B
