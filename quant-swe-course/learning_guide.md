# Learning guide

How to work through the course for the WorldQuant Senior Software Engineer posting in Hanoi and Ho Chi Minh City, a data platform role.

## Before you start

Ask the recruiter which rounds the loop has, how long each one is, which language you may use, and whether there is an online test. Write the answers down. The plan below assumes an online or live coding round, a Python and systems depth round, a system design round about a data platform, and a leadership and incident round.

## How to study one lesson

1. Read "Picture the idea" or "The problem" and answer the first prompt in writing before you scroll. A wrong guess you wrote down teaches more than a right one you only thought.
2. Work the small case by hand, with paper or a scratch file. Every number in a lesson has its inputs next to it, so you can check each step.
3. At "Explain It to a Friend", write your own four or five sentences before you open the model explanation. Then compare: mark anything the model says that you left out or got wrong.
4. Do the practice in order: follow the solved case, finish the half-solved one, solve one alone, then carry it to a new setting. Open the model answer only after you have an answer of your own.
5. Answer the quiz and read every explanation, including the ones you got right. If you guessed, count it as wrong.
6. Answer the "Questions an interviewer will ask" out loud, with a two-minute timer, before you open the strong answers. Record yourself once a week and listen back.
7. Work through "Build on earlier lessons". You are not expected to remember the earlier lesson: each question names it and gives its main idea as a hint. Build your answer from the hint and the lesson you just read, write it down, then compare. Open the earlier lesson through its link only if the hint is not enough.
8. Build the project and grade it against the rubric. Mark the lesson complete only when you meet the pass mark.
9. Three days later, answer the "Recall without looking" prompts on paper. If you miss one, reread that section and put the prompt back in the queue for the next week.

## What mastery looks like for one lesson

A lesson is done when all of these are true, not when you have read it:

- You meet the build project's pass mark against its rubric.
- You score at least four of five on the quiz without guessing.
- You can give each interview answer in under two minutes, and your recording covers the main points of the strong answer.
- Three days later you answer every recall prompt from memory, and a week later you still can.

## Weekly rhythm

Plan for about 8 to 12 hours a week. A typical week:

| Day | Work | Time |
|---|---|---|
| 1 to 4 | New lessons from the week's row, about one a day. In weeks with five or six lessons, do each problem on the same day as its module, since a problem takes about half as long. | 1.5 to 2 hours |
| 5 | Review session: recall prompts from three and ten days ago, the open entries in your mistake log, and three pattern drills. | 1 hour |
| 6 | Practice under time: two coding problems at 45 minutes each, or one design mock at 45 minutes, depending on the week. | 1.5 to 2 hours |
| 7 | Rest, or catch up. If you are more than one lesson behind, move the "Also" work to the next week rather than skip the review session. | |

The review session matters more than the new lesson. Spaced recall, where you answer a prompt from memory a few days and then a week or two after you learned it, is what keeps a twelve-week course in your head on interview day.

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

## Checkpoints

Stop at the end of weeks 4, 8, and 11 and run a checkpoint before you start new material. If you miss a checkpoint, spend the next week on the lessons it exposed, and push the plan back a week.

| After week | Checkpoint | Pass mark |
|---|---|---|
| 4 | Timed coding mock: two medium problems in 90 minutes, with tests, plus five recall prompts drawn at random from modules 1 to 12. | Both problems pass your tests, and you answer at least four of the five prompts. |
| 8 | Data platform mock: 45 minutes on "design a nightly vendor ingestion pipeline with a catalog API", plus one incident walkthrough of problem 10 or 20 from memory. | You state numbers before boxes, name the crash windows and the idempotency key, and give an SLO. |
| 11 | Full design mock with a friend or a recording: one of the module 26 worked prompts, without notes. | You finish requirements and numbers in ten minutes, and you can say what breaks first at ten times the load. |

## How you know you are ready

- You pass every lesson's rubric at its stated pass mark.
- You can explain each of the ten patterns with an example from your own work.
- You finish two medium coding problems in 45 minutes with tests, three times in a row.
- You can run a 45-minute design for a data platform, such as ingesting 1,000 vendor datasets a night with a catalog API, with capacity numbers, failure modes, an SLO, and a rollout plan, without notes.
- You have five leadership stories with numbers you can defend under follow-up questions, including one incident with its root cause and the actions that came out of it.
- You can explain how you use AI coding agents at work and the guardrails you keep around them.
