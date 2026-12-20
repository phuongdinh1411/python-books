MODULE = {
    "id": "27-leading-as-senior",
    "lede": "Handle incidents, defend designs, and tell stories about your work that hold up when a senior interviewer asks the third follow-up question.",
    "diagram": {
        "alt": "Pipeline of a story: situation, task, action, result with a measured baseline, and the lesson learned.",
        "figcaption": "A strong story spends most of its time on your actions and ends with a result measured against a baseline over a stated period, then what you would do differently.",
        "spec": {
            "archetype": "pipeline",
            "title": "A leadership story that survives follow-ups",
            "boxes": [
                {"label": "Situation", "sub": "stakes, who, when"},
                {"label": "Action", "sub": "what you decided"},
                {"label": "Result", "sub": "9 to 1 late per month"},
                {"label": "Lesson", "sub": "what changed after"},
            ],
            "caption": "Separate \"I decided\" from \"we shipped\", and give every number a baseline and a period.",
        },
    },
    "example": (
        "Suppose an interviewer asks you to describe a time you improved a team's reliability. One answer says the team \"made the pipeline much more reliable\". "
        "Another says late data releases fell from 9 a month to 1 over the third quarter after you proposed and built a publication gate, and that two other "
        "engineers wrote the alerting. The second answer invites follow-up questions you can answer; the first invites doubt."
    ),
    "metaphor": (
        "Leading an incident works like a ship's officer during a fire drill. One person gives orders and keeps the log, others fight the fire, someone else "
        "talks to the passengers, and nobody stops to work out who left the stove on until the fire is out. The investigation comes afterwards, and it asks "
        "why the ship let one stove start a fire, not who to blame."
    ),
    "test": (
        "Change one condition: the interviewer asks for a time you were wrong and it cost something. Predict which parts of the story shape change, and which "
        "sentence would show you learned from it rather than describing a disguised success."
    ),
    "grid": [
        ("What do senior interviewers listen for beyond technical skill?",
         ["Whether you own outcomes, make trade-offs visible, and grow others.",
          "Whether your stories hold up under detailed follow-up questions."]),
        ("Act calmly in incidents, decide in writing, and give evidence in stories.",
         ["In an incident, contain the damage before you diagnose it.",
          "In a story, show your own decisions with measured results."]),
        ("Incident roles, design documents, decision records, stories, and metrics.",
         ["An incident commander coordinates while others fix and communicate.",
          "A decision record says what was chosen, why, and what was rejected."]),
        ("A metric needs a baseline, a result, a period, and your share in it.",
         ["\"From 9 to 1 late releases a month over Q3\" can be checked.",
          "\"Much more reliable\" cannot be checked by anyone."]),
        ("Three teams each want a feature, and you can build one.",
         ["Score each by value, risk, and how reversible it is.",
          "Say no to two in writing, with when they could happen."]),
        ("Process helps until it costs more than the problems it prevents.",
         ["Small trading teams distrust process without a clear payoff.",
          "A story about adding steps must show what they caught."]),
    ],
    "teach_back": (
        "At senior and lead level, interviewers want to know how you behave when things go wrong and how you make others better. In an incident, I stop the "
        "damage first, for example by pausing trading or publication, then make sure people know what is happening, and only then dig into the cause; the "
        "review afterwards asks why the system allowed the failure, not who to blame. In design disagreements I write down the options, the evidence, and the "
        "decision. In interviews I tell stories with my own decisions and numbers I can defend, such as late releases falling from 9 to 1 a month over a "
        "quarter. Stories without baselines fall apart on the second follow-up question."
    ),
    "core": [
        ("Leading an incident", """
In a trading or research incident, the order of work differs from a normal outage. First contain: if a system is sending wrong orders or publishing wrong
data, stop it, even at the cost of an hour of trading, because trading on wrong data is worse. Second, assess the exposure: which positions, datasets, and
researchers are affected. Third, communicate: a short status with what is known, what is stopped, and the time of the next update.

Assign roles once more than two people are involved. The incident commander coordinates and decides; the operations lead fixes; a communications lead keeps
traders and managers informed. Diagnose only after the bleeding stops, using recorded data. Afterwards, write a blameless review: a timeline, the contributing
factors, what detected the problem and what would have detected it sooner, and actions with owners and dates.
"""),
        ("Making and defending decisions", """
For any decision others will live with, write a short design document: the problem, the constraints, two or three options with their costs, the choice, and
what would make you change your mind. Share it before building, set a deadline for comments, and record the decision. A written record ends the same argument
coming back every month, and it lets a new engineer see why the system looks the way it does.

When someone objects, restate the objection until they agree you understood it, then separate what is known from what is assumed. Propose a small,
reversible experiment when the evidence is thin, such as running the new design in shadow mode for two weeks and comparing outputs. Distinguish a blocking
objection, one that threatens correctness or an invariant, from a preference about style, and handle them differently.
"""),
        ("Stories that survive follow-up questions", """
Prepare five or six stories that cover the common questions: an incident, a disagreement, a mistake you owned, raising the bar on testing or deployment,
mentoring someone, and saying no to a stakeholder. Use the STAR shape, situation, task, action, result, and add the lesson. Spend most of the time on your
actions and say clearly which decisions were yours.

Every number must survive "how did you measure that?". Give the baseline, the result, the period, and what else changed at the same time. "Release
incidents fell from 6 to 1 a quarter after the gate, during a period when the team and the vendors stayed the same" holds up. Work at quant firms is close to
traders and researchers, so also prepare a story about explaining an engineering trade-off in their terms: research speed, slippage, or risk.
"""),
    ],
    "small_case": """
Turn a weak answer into a strong one. Weak: "I led a project that made our data pipeline a lot more reliable, and the team was really happy."

Strong, in STAR order: "Our vendor price files arrived late or wrong about 9 times a month, and each time researchers ran simulations on stale data
(situation). I owned the ingestion service (task). I proposed a publication gate that checks each file's dates, row counts, and checksum against the
previous day before anything is published, built the gate myself, and asked two colleagues to own the alerting and the vendor contacts (action). Over
the third quarter, late or wrong releases reaching researchers fell from 9 a month to 1, while the vendors and the team stayed the same (result). I learned
to measure the baseline before proposing a fix, because the first number convinced the head of research faster than the design did (lesson)."

The strong version has a baseline, a result, a period, a split between "I" and "we", and a lesson that changed how you work.
""",
    "campus": (
        "In a lead interview at a quant firm, the panel asks: \"A senior researcher wants a new signal library in production tomorrow, skipping your test suite, "
        "because it is a small change.\" You describe stopping to ask what the change touches, offering to run it in shadow mode overnight with outputs compared "
        "against production, and agreeing a go-live time after the comparison, so the researcher gets speed and the firm keeps its checks."
    ),
    "boundary": (
        "The STAR shape fits behavioural rounds. It fits poorly in a casual conversation with a hiring manager, where a two-minute story told naturally lands "
        "better than a recited structure, so practise both the short and the full version."
    ),
    "trap": """
The tempting habit in behavioural rounds is to describe what the team did, with "we" throughout, because it sounds modest and team-minded. It is tempting
because claiming credit feels awkward, and most real work is shared.

The weak answer in the small case shows the cost. "We made the pipeline more reliable" leaves the interviewer unable to tell whether you designed the fix,
reviewed it, or watched it happen, and a senior role is hired for what you decide. The follow-up "what was your part?" then gets an answer you have not
prepared.

The repair is to say "I" for your decisions and "we" for the team's delivery, in the same story, and to name others' contributions by role. That is both
honest and specific.
""",
    "moves": [
        ("walk-the-crash-windows",
         "In an incident review, walk every crash window in the failed process. A stale price release usually passed through several steps that each assumed the "
         "previous one had checked the data, and listing those gaps is how the review finds systemic fixes instead of a person to blame."),
    ],
    "recall": [
        "What is the order of work in a trading incident, and why does containment come first?",
        "What four parts does a metric in a leadership story need?",
        "How do you tell a blocking objection from a preference in a design review?",
    ],
    "show": (
        "Write two stories from your own career in the STAR shape with a lesson: one about an incident and one about a decision others disagreed with. For each, "
        "list the three follow-up questions you would least like to hear and write your answers."
    ),
    "practice": {
        "worked": """
Prompt: "Three desks each want a feature this quarter; you have capacity for one." Score each request: desk A's feature saves an estimated $40,000 a month in
trading costs and is easy to reverse; desk B's is a regulatory report due in five months, low value but required; desk C's is a dashboard the head of desk
likes. Build A now, schedule B for next quarter with its deadline in mind, and tell C in writing why it is third and when it could happen.
""",
        "faded": {
            "prompt": """
During an incident, a vendor file has shipped yesterday's prices as today's, and 40 simulations used them. The first step, pausing downstream publication, is
done. Write the next three steps in order and the first status message.
""",
            "solution": """
Assess: list the affected dataset release and the 40 simulations, and check whether any live system consumed the data. Communicate: "EU prices for today
are a copy of yesterday's. Downstream publication is paused; 40 simulations are affected. Next update at 09:45." Then fix and verify: reload the correct file
into a new release, rerun the affected simulations, and only then diagnose why the bad file passed.
""",
        },
        "independent": {
            "prompt": """
Write a two-minute answer to "Tell me about a time you were wrong." It must name your decision, the evidence that showed it was wrong, when you said so, what
it cost, and what you changed afterwards.
""",
            "model": """
A strong answer picks a real decision, for example choosing a database for a workload that later outgrew it, says what signal showed the mistake and how
soon you raised it, states the cost plainly, such as a three-week migration, and ends with a changed practice, such as load-testing at ten times expected
volume before choosing storage. A weak answer turns into a hidden strength, such as caring too much about quality.
""",
        },
        "transfer": {
            "prompt": """
A hospital's new patient-records system goes down during a night shift. Map the incident roles and order of work from this module onto the hospital.
""",
            "model": """
Contain first: switch wards to the paper fallback so patient care continues. Assess which wards and records are affected. Communicate on a fixed schedule to
ward leads. One person coordinates, IT staff fix, and a manager handles communication. The review afterwards asks why the system allowed the outage, the same
blameless question as in a trading incident.
""",
        },
    },
    "quizzes": [
        {
            "q": "A system is publishing wrong prices to researchers. What should the incident lead do first?",
            "options": [
                "Stop publication, so no more wrong data reaches simulations while the cause is found.",
                "Find the root cause, so the fix is correct before anything else in the system changes.",
                "Write the postmortem, so the timeline is recorded while everyone still remembers it.",
            ],
            "correct": 0,
            "explain": "Containment comes first because every minute of wrong data spreads the damage. Diagnosis follows once the bleeding stops, using the recorded data. The postmortem comes after recovery, when there is time to write it properly.",
        },
        {
            "q": "Which result statement holds up best under follow-up questions?",
            "options": [
                "Late releases fell from 9 a month to 1 over Q3, with the team and vendors unchanged.",
                "The pipeline became far more reliable, and everyone on the team noticed it quickly.",
                "We cut incidents by 90%, which made the platform the best it had ever been for us.",
            ],
            "correct": 0,
            "explain": "The first gives a baseline, a result, a period, and a note on what else stayed constant, so it can be checked. The second has no number at all, and the third gives a percentage with no baseline or period, which the next question will ask for.",
        },
        {
            "q": "In a design review, a colleague objects that your design could publish a release before all its files are copied. How should you treat it?",
            "options": [
                "As blocking, because it threatens a correctness invariant, and resolve it before shipping.",
                "As a preference, because they would have designed it differently, and note it for later.",
                "As out of scope, because copying files belongs to another team's system and not yours.",
            ],
            "correct": 0,
            "explain": "A possible partial release breaks the guarantee that readers see complete data, which is the kind of objection that blocks. Preferences about structure or naming can wait. Ownership by another team does not remove the risk from your design.",
        },
        {
            "q": "Why use \"I\" for decisions and \"we\" for delivery in a leadership story?",
            "options": [
                "It shows what you decided while giving the team honest credit for building it.",
                "It makes the story shorter, since interviewers prefer answers in the first person.",
                "It avoids questions about the team, since interviewers only care about your work.",
            ],
            "correct": 0,
            "explain": "Senior roles are hired for judgment, so the interviewer needs your decisions, and naming the team's part keeps the story honest. Length is not the reason, and interviewers often ask about the team, especially for lead roles.",
        },
        {
            "q": "A senior researcher wants to skip tests and ship a library tomorrow. Which response fits a lead role best?",
            "options": [
                "Offer a shadow run overnight that compares outputs, then agree a go-live time after it.",
                "Refuse firmly, since the testing policy applies to everyone whatever the deadline is.",
                "Approve it, since researchers know their code best and slowing them hurts the firm.",
            ],
            "correct": 0,
            "explain": "A shadow run keeps the safety check while giving the researcher most of the speed they asked for, which shows judgment instead of rule-following. A flat refusal and a blind approval both fail to weigh the trade-off.",
        },
    ],
    "build": {
        "goal": "A story bank of five STAR stories with lessons, each with a checked metric and prepared answers to three follow-up questions.",
        "steps": [
            "Pick five stories: an incident, a disagreement, a mistake you owned, raising the bar on quality, and mentoring or saying no.",
            "Write each in STAR order with a lesson, keeping the action part longest, and mark every \"I\" and \"we\" deliberately.",
            "For each number, write the baseline, the result, the period, and what else changed, or replace the number with an honest observation.",
            "Write three hard follow-up questions per story and a short answer to each, then tell each story aloud in two minutes.",
        ],
        "check": "a colleague who reads each story can find your decision, the baseline, the period, and the lesson without asking, which is a rubric check, not code.",
        "stretch": "record a mock behavioural round with a colleague asking the follow-ups, and rewrite the story that drew the most questions.",
        "mine": (
            "Choose the story you are least comfortable telling, often the mistake. Rewrite it until the lesson describes a practice you changed, and tell it to "
            "someone who will push back."
        ),
        "rubric": [
            ("Your decisions are clear", "Each story says which decisions were yours, in the first person."),
            ("Metrics can be checked", "Every number has a baseline, a result, and a period."),
            ("Follow-ups are prepared", "Three hard questions per story have written answers."),
            ("Lessons change behaviour", "Each lesson names something you now do differently."),
        ],
        "threshold": "all four rows pass for at least five stories, including the mistake.",
        "weak": "stories in the team voice with round percentages and no period, which sound fine once and collapse on the first \"how did you measure that?\".",
        "repair": "if a number has no baseline, either find the data or replace it with what you observed and how you would measure it now.",
    },
    "glossary": [
        ("Incident commander", "The person who coordinates an incident response, decides priorities, and keeps others informed."),
        ("Blameless postmortem", "An incident review that asks how the system allowed a failure, not who to blame."),
        ("Design document", "A short written proposal with the problem, options, choice, and reasons, shared before building."),
        ("Decision record", "A brief note of what was decided, when, why, and which alternatives were rejected."),
        ("STAR", "A story structure: situation, task, action, result, often followed by the lesson learned."),
        ("Shadow mode", "Running a new system on real inputs without acting on its outputs, to compare it with the current one."),
    ],
}

MODULE["deeper"] = [
    ("Status updates during an incident", r"""
People affected by an incident want the same few facts every time, so give them in the same order. What is happening, in one sentence.
What is affected, with names: which systems, datasets, desks, or researchers. What has been done, especially anything stopped. What
people should do or not do. When the next update will come. Post updates on a schedule, such as every 30 minutes, even when nothing has
changed, because silence makes people start their own investigations.

```text
[SEV2] 09:42 update 2
What: Equity close prices for 2024-06-03 were published with 2024-05-31 values.
Affected: features v2024-06-04 and all simulations started after 06:10 that read them.
Done: release rolled back to v2024-06-03 at 09:35; nightly feature job paused.
Action for you: rerun simulations started after 06:10; results before 06:10 are fine.
Next update: 10:15, or sooner if the cause is confirmed.
IC: Linh. Ops: Marco. Comms: this channel.
```

Name a severity scale in advance, for example by money at risk and number of users affected, so nobody argues about it at 3 a.m.
Declare early and downgrade later. An incident declared too high costs a few people an hour; one declared too low can cost a day of
research or a trading loss.
"""),
    ("A review that leads to change", r"""
A blameless review asks how the system let a reasonable person make the mistake, because "be more careful" changes nothing. Write the
timeline from logs first, with times, so the discussion starts from facts. Then ask, for each step, what made the failure possible and
what would have caught it sooner.

Take a short example. A config change disabled a row-count check on one vendor feed while a migration was tested, and nobody turned it
back on. Two weeks later the vendor sent a half-empty file, and features for 40% of the universe went missing for a day. Contributing
factors: the check could be disabled with no expiry; disabling it raised no alert; the config change had no review; the downstream
feature job did not check its own input coverage. Actions, each with an owner and a date: give check overrides an expiry and an alert,
require review for config changes to checks, add a coverage check to the feature job, and add the half-empty file to the regression
suite.

Track the actions to completion and report on them. A review whose actions stay open is the most common way the same incident happens
twice.
"""),
    ("Deciding what the team works on", r"""
At senior and lead level you shape what gets built, which means saying no to good ideas. Make the trade visible. Keep a list of
candidate work with a rough cost and the problem each one solves, in numbers when you can: hours of researcher time lost a week, number
of incidents a quarter, days of delay in onboarding a dataset. Rank by value per effort, then adjust for risk and for dependencies.

Reserve a fixed share of capacity, such as 20%, for maintenance and reliability work, and agree on it with your manager in advance. That
stops every quarter from being a negotiation about whether fixing the flaky pipeline matters.

When you say no to a stakeholder, give them options: what you can do now at lower scope, what it would take to do the full version, and
when it could fit. "We can add the new vendor's prices to the nightly load next week without corrections support, or with corrections in
four weeks" gives a researcher something to decide, which "not this quarter" does not.
"""),
    ("Growing the people around you", r"""
A senior engineer's output includes what the team can do without them. Delegate in steps. For someone new to an area, describe the
problem and the approach and review closely. As they gain confidence, describe only the problem and review the design. Later, let them
own the area and ask only for a summary. Say which step you are on, so the other person knows how much is theirs to decide.

Raise the bar through everyday habits. Write the design document template and use it yourself. Leave review comments that teach,
with the reason and a link, so the same issue does not need repeating. Pair on the first on-call shift for someone new. Write down the
thing everyone asks you, such as how to replay a day of the matching engine, and point people to it.

When a colleague is struggling, talk to them early and privately, with specific examples and a clear picture of what good looks like.
Agree on a plan with check-ins. Many of these problems come from unclear expectations, and they are easier to fix in week two than in
month six.
"""),
    ("Estimates and bad news", r"""
Give estimates as ranges with the main risk named: "three to five weeks; the risk is whether the vendor's history files match their
live format." A single number sounds precise and is usually wrong. Break the work into milestones that each deliver something checkable,
such as "corrections for one vendor in staging", so progress is visible and a slip shows early.

When a date is going to slip, say so as soon as you know, with the new range and what you are doing about it. Bad news delivered early
gives the other person options, such as cutting scope, adding help, or moving a dependent plan. Bad news delivered on the deadline gives
them only a problem.

Keep a short weekly note for stakeholders with what shipped, what is next, and any risks. It takes ten minutes, and it is the main
reason people trust a team's dates.
"""),
    ("What the leadership round looks for", r"""
Interviewers in this round listen for a few signals. Ownership: you say "I" for your decisions and "we" for the team's work, and you
can tell them apart. Judgment: you can explain why you chose one option over another and what you gave up. Learning: your stories
include a mistake and what you changed afterwards. Influence: you moved people who did not report to you, with evidence and patience.
Impact: the result has a number, and the number survives questions.

They also listen for warning signs. Every problem in a story was someone else's fault. The story has no conflict or difficulty in it.
The numbers change between follow-ups. The candidate cannot say what they would do differently. Read your stories aloud to a friend and
ask them to probe each number and each decision three times. The third question is where weak stories fall apart.

Map your stories to the common prompts before the interview: a disagreement, a failure, a time you led without authority, an incident,
a hard trade-off, a time you mentored someone, and a time you changed your mind. One story can cover two prompts, but have at least five
distinct ones.
"""),
]

MODULE["interview"] = [
    ("Tell me about a time you disagreed with a technical decision made by someone more senior.", r"""
A strong answer names the decision and why it mattered, shows you first made sure you understood their reasons, and describes the
evidence you brought, such as a benchmark, a failure case, or a cost estimate. It says how you raised it, in writing or a short meeting,
and what happened: they changed course, you were persuaded, or you agreed to an experiment. Close with the outcome in numbers and what
you learned about raising disagreement. Avoid stories where you were right on every point and they were wrong on every point.
"""),
    ("Describe a project that failed. What was your part?", r"""
Pick a real failure where you had a meaningful role. Say what the goal was, what went wrong, and the decisions you made that
contributed, stated plainly. Then what you did once it was clear it was failing: how early you raised it, what you salvaged, and how you
told stakeholders. End with the specific habit you changed, such as building a thin end-to-end version first, and evidence that you
applied it on a later project.
"""),
    ("How do you decide between a research team's urgent request and a reliability project already in progress?", r"""
Put both in the same terms: cost of delay for the request, such as researcher-days blocked, and the risk carried by pausing reliability
work, such as incident probability and impact. Check whether the request can be met at lower scope or by someone else. Make the
trade-off visible to both stakeholders and your manager instead of deciding it alone. Protect a fixed share of capacity for reliability
so this is not decided from scratch each time, and give a dated plan for whatever you defer.
"""),
    ("A strong engineer on your team keeps shipping without tests and argues it slows them down. What do you do?", r"""
Talk privately, with specific examples and their cost, such as an incident or a rollback that a test would have caught. Listen for a
real cause: slow test infrastructure, unclear standards, or pressure from a deadline. Agree on a concrete expectation, such as tests for
any change to money or data paths, and make it easier to meet by fixing slow tooling or pairing on the first few. Follow up in review.
If it continues, escalate with your manager, because the team's standard has to apply to everyone.
"""),
]

MODULE["deeper"].append(("Your first ninety days", r"""
Senior hires are judged early on whether they learn the system before changing it. A plan with three stages works well, and saying it
in an interview shows you have done this before.

In the first month, learn how the work flows. Get a local build running and ship one small change through the full path, from review
to deploy, so you find the slow and fragile steps yourself. Read the last few incident reviews, which show where the system
hurts. Meet the researchers and traders who use your team's work and ask each one what they wait for and what they no longer trust.
Write down what surprises you, because after six weeks you will stop noticing it.

In the second month, take on a problem the team already knows about and finish it. Pick one with a clear measure, such as a nightly job
that misses its deadline twice a week, or a test suite that fails one run in twenty. Agree the measure with your manager before you
start, and report it after.

In the third month, propose something larger, built from what you learned: the two or three problems you heard from several users, with
numbers where you have them. Present options with their costs, ask for the decision you need, and name what you would stop doing to
make room. By then you also know who decides what, so you can bring the proposal to the right people.

Throughout, take on-call shifts as soon as you are allowed, because a page shows you how the system fails and who you call when it does.
"""))

MODULE["interview"].append(("What would you do in your first three months on our research platform team?", r"""
First month: get a change through the full build and deploy path, read recent incident reviews, and meet the researchers who use the
platform to learn what they wait for and what they distrust. Second month: finish one known problem with a clear measure agreed with my
manager, such as a job that misses its deadline. Third month: propose a larger improvement based on what several users reported, with
options, costs, and what we would stop doing. I would also join on-call early, because it shows where the system fails.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('17-reliable-pipelines',
     'Write, audit, publish checks new data before any reader can see it.',
     'Stale prices shipped because a job reported success without checking the data. How does a publication gate appear in your incident story for the leadership round?',
     'As an action that came out of the review. For example: stale prices shipped because the job reported success without checking freshness; the action was a publication gate that audits row counts and the latest date before readers see the data, plus a page when the gate fails. The story names the decision you made, the number that changed afterwards, and how you checked it held.'),
    ('09-clean-code-and-review',
     'Rank review comments by impact: anything that gives wrong answers first, style last.',
     'In a design review you lead, a colleague raises five concerns, and one says the design could publish a release before all its files are copied. How do you run the discussion?',
     'Treat the comments by impact, not by order. The copy-before-publish concern threatens a correctness invariant, readers seeing a release with missing files, so it is blocking: agree on it first, and do not ship until it is resolved, for example by publishing only after a manifest of copied files is verified. Then decide the remaining four together, and record each as blocking, follow-up, or declined with a reason, so the colleague sees how their input was used.'),
]
