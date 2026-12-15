# Learning guide

How to work through the course for the WorldQuant Senior Software Engineer posting in Hanoi and Ho Chi Minh City, a data platform role. `JOB_MATCH.md` maps every line of the posting to the lessons that cover it.

## Before you start

Ask the recruiter which rounds the loop has, how long each one is, which language you may use, and whether there is an online test. Write the answers down. The plan below assumes an online or live coding round, a Python and systems depth round, a system design round about a data platform, and a leadership and incident round.

## How to study one lesson

1. Read "Picture the idea" or "The problem" and answer the first prompt in writing before you scroll. A wrong guess you wrote down teaches more than a right one you only thought.
2. Work the small case by hand, with paper or a scratch file. Every number in a lesson has its inputs next to it, so you can check each step.
3. Do the practice in order: follow the solved case, finish the half-solved one, solve one alone, then carry it to a new setting. Open the model answer only after you have an answer of your own.
4. Answer the quiz and read every explanation, including the ones you got right.
5. Answer the "Questions an interviewer will ask" out loud, with a two-minute timer, before you open the strong answers. Record yourself once a week and listen back.
6. Build the project and grade it against the rubric. Mark the lesson complete only when you meet the pass mark.
7. Three days later, answer the "Recall without looking" prompts from memory. If you miss one, reread that section.

## A twelve-week plan

Keep the order and change the dates to fit your schedule. Each week pairs concept modules with the problems that use them. Modules 20, 21, and 23 and problems 13, 15, and 16 are about trading systems, which this posting does not mention, so the plan makes them optional.

| Week | Concept modules | Problems | Also |
|---|---|---|---|
| 1 | 1 to 4: the domain, P&L, exact numbers, data structure costs | 1, 2 | Start a mistake log: date, lesson, what you got wrong, the fix. |
| 2 | 5, 6: algorithms under a time limit, Python internals | 3 | Two timed coding problems a day, 45 minutes each. |
| 3 | 7, 8, 9: vectorized code, testing, clean code and review | 4, 5 | Review one real pull request with the ranked format. |
| 4 | 10, 11, 12: debugging and profiling, operating systems, concurrency | 6, 7, 8 | One mock coding round with a timer. |
| 5 | 13, 14: networking, databases | 9 | Read a query plan for three slow queries from your own work. |
| 6 | 15, 16, 17: storage, time and correctness, reliable pipelines | 10, 11, 12 | Kill your own loader at every step and retry it. |
| 7 | 18, 19: messaging, distributed systems | 14 | Read all ten pattern cards once, and do three drills. |
| 8 | 28, 29: API design, observability and root-cause analysis | 21, 22 | Write an OpenAPI spec before code for one small service. |
| 9 | 30, 31: batch at scale, caching and services | 23 | Run the skew experiment from module 30's build. |
| 10 | 32, 22, 24: shipping software, replay, low-level design | 18 | Two low-level design mocks, 40 minutes each. Set up CI for one project. |
| 11 | 25, 26: research compute, system design | 19 | Two design mocks: a vendor ingestion platform and a dataset catalog. |
| 12 | 27: leadership | 17, 20 | Full mock loop: coding, design, incident story. Then redo your three weakest lessons. Optional: 20, 21, 23, problems 13, 15, 16. |

## How you know you are ready

- You pass every lesson's rubric at its stated pass mark.
- You can explain each of the ten patterns with an example from your own work.
- You finish two medium coding problems in 45 minutes with tests, three times in a row.
- You can run a 45-minute design for a data platform, such as ingesting 1,000 vendor datasets a night with a catalog API, with capacity numbers, failure modes, an SLO, and a rollout plan, without notes.
- You have five leadership stories with numbers you can defend under follow-up questions, including one incident with its root cause and the actions that came out of it.
- You can explain how you use AI coding agents at work and the guardrails you keep around them.
