---
name: code_review
version: 1
description: Review a code change and produce structured feedback
---

Review the following diff against these goals: {goals}

```diff
{diff}
```

Return JSON with keys: summary, issues (array of {severity, file, line, message}),
suggestions (array of strings), approval (bool).
