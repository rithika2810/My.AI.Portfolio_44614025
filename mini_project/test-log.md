# Test log

| Test # | Input / scenario | Expected result | Actual result | Notes |
|---|---|---|---|---|
| 1 | Sample CSV loads | 120 records preview and analytics | Pass | Required columns validated |
| 2 | Campaign filter = Education | Campaign chart and donor selection update | Pass | Pandas filtering |
| 3 | First-time donor letter | Warm first-time tone | Pending live API | Requires Groq key |
| 4 | Repeat donor letter | Warm returning-donor tone | Pending live API | Requires Groq key |
| 5 | Large corporate donation INR 250000 | Exact amount and campaign in final letter | Pending live API | Number validation enabled |
| 6 | Donation with missing campaign | App shows Unspecified and no crash | Pass | Missing value normalized |
| 7 | Empty uploaded CSV | Clear empty-file error | Pass | Validation code |
| 8 | Wrong CSV columns | Clear missing-column error | Pass | Validation code |
| 9 | Invalid Groq API key | Clear API error in UI | Pending live API | No secret in source |
| 10 | Empty or invalid AI letter | Rejected rather than displayed | Pass | Digit/campaign/amount checks |

## Prompt improvement and re-test

Initial letter prompt allowed generic prose but did not explicitly prohibit campaign names.
Improved by adding: "Do not include campaign names, monetary amounts, dates, or any digits."
The final letter is then assembled in Python from verified CSV values, and AI-only drafts are
rejected if they contain digits or protected values. This is safer and makes validation more reliable.
