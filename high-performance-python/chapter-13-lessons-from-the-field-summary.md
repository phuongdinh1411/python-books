# Chapter 13: Lessons from the field

*High Performance Python, 3rd edition*

The last chapter is a set of essays by people who use Python for performance-sensitive work in data science, journalism, insurance, finance and machine learning. The common thread is that the largest gains often come from understanding the problem better, before any code is optimized. The book's code repository has no examples for this chapter, so the summaries below have not been checked against code.

## Developing a high-performance machine learning algorithm

- Look at the data yourself before trusting automated checks. Plotting a few samples often finds problems faster than summary statistics.
- Build small analysis tools specific to the problem. Generic dashboards miss domain-specific patterns.
- Choose an evaluation metric that matches the business decision. The example: a model tuned to minimize mean squared error, when the business only cared how many days had more than 100 trucks.
- Form hypotheses and test them, instead of searching blindly over model settings.

## High-performance computing in journalism

A newsroom investigated whether internet providers offered worse prices to lower-income neighborhoods. That meant collecting price quotes for a very large number of addresses.

- Driving the providers' websites with Selenium managed about 300 addresses a day, which would have taken years for the full dataset.
- The team found the internal APIs the websites called, and used `requests.Session` to keep cookies across the multi-step quote process.
- Rewriting the collector with `aiohttp` (chapter 9) raised throughput to about 300,000 addresses a day, a thousandfold increase. Rotating residential IP addresses kept them under rate limits.

The lessons: read earlier work and talk to people who know the domain before you build, run small tests early to see what is feasible, and look for a lower-level interface before scaling a slow one.

## Cyber reinsurance

The essay's main point is that "high performance is often more about the code you didn't write than the code you did."

1. Start with clear requirements. Question them and simplify where you can. The most expensive performance failure is solving the wrong problem well.
2. Learn the domain. In insurance and finance, understanding the business is often what separates a useful model from one that is technically correct and useless.
3. Defend against bad data:
   - Use `assert` to write down your assumptions while developing.
   - Raise exceptions with clear messages instead of letting bad values flow downstream.
   - Log the shape and key statistics of data as it moves through each transformation.
   - Add type hints so editors and type checkers catch mistakes early.
   - Validate DataFrames at run time with Pandera, which checks column types, value ranges and custom rules.
   - Generate exploratory reports with `ydata-profiling` to look at new data before you use it.
4. Manage technical debt deliberately. Machine learning systems pile it up quickly. Version data and models, automate pipelines, and make runs reproducible, with tools such as MLflow or a cloud ML platform.

## Python in quantitative finance

- Make NumPy vectorization the default for numerical pipelines, so the heavy work runs in BLAS and compiled loops instead of Python.
- For event-driven logic, small explicit state machines in Python are readable and easy to test.
- Your own time is usually the scarcest resource. Before optimizing, ask whether the time saved will exceed the time spent writing and maintaining the change.

## Optimizing versus thinking

A team spent weeks building and tuning a machine learning model to predict how many trucks would arrive at a warehouse. In the last week, a conversation turned up a table of cart rentals: suppliers rented carts three to five days before delivering. The number of rented carts predicted the number of trucks directly. In the author's words, "this wasn't a machine learning problem; it was a SQL problem." A query and a division replaced the model. Ask how the business works before you decide what to optimize.

## Making word2vec faster than Google's C (Radim Řehůřek, Gensim)

Radim ported Google's word2vec from C to Python for Gensim, and ended up about four times faster than the original C code. The steps:

| Step | Result |
|---|---|
| Straight Python port | slow baseline |
| NumPy version | about 100 times faster than the plain Python port |
| Cython for the 20-line hot spot | about the same speed as the C original |
| BLAS calls such as `axpy` for the vector updates | about 4 times faster than the C original |
| Releasing the GIL in Cython and using threads | about 3 times faster again |
| Reusing a preallocated work buffer | a further gain |

His lessons:

1. Stream the training data with generators, so memory stays constant however large the corpus is.
2. Call BLAS for vector math. Vendors tune those routines by hand for each processor, and a custom C loop rarely beats them.
3. Profile to find the small hot spot, and compile only that.
4. Release the GIL in compiled code (`with nogil:`) so threads can run CPU work in parallel.
5. Preallocate buffers. At tens of thousands of sentences a second, even one `malloc` per sentence shows up in the profile.
6. Keep the clear NumPy version. It is the reference that tests the optimized one.

## Large-scale social media analysis

The system matched millions of tweets a day against hundreds to thousands of regular-expression patterns. Running every pattern against every tweet was too slow, even across a cluster.

The fix was a pre-filter. All the literal keywords from the patterns go into an Aho-Corasick automaton, a trie with extra links. One pass over a tweet, linear in its length, finds every keyword it contains. Only the few patterns whose keywords appeared are then run as regular expressions. As the authors put it, "rather than evaluating hundreds or thousands of regex patterns against every input, we rule out the majority and need to process only a handful for each tweet." The result was 10 to 100 times faster than running every pattern.

A better algorithm that shrinks the problem beats micro-optimizing the expensive step.

## Themes across the chapter

1. Make sure you are solving the right problem. Domain knowledge and clear requirements give the largest gains.
2. Stream data so memory use does not grow with input size.
3. Validate data early. Silent bad data wastes more time than slow code.
4. Profile, then optimize the small part that takes most of the time.
5. Use existing tools: NumPy and BLAS, trie and automaton libraries, managed platforms.
6. Prefer small, simple tools that do one thing. They last longer than large frameworks.
7. Talk to the people who own the problem before you write code.

## Self-check

1. In the truck example, what made the model unnecessary?
2. Why did BLAS beat the hand-written C loops in word2vec?
3. How does an Aho-Corasick pre-filter reduce regular-expression work?

Answers: (1) a cart rental table that already predicted truck arrivals, found by talking to the business; (2) BLAS routines are tuned by hand for each processor's vector instructions and caches; (3) one linear pass finds which keywords are present, so only the few patterns that use them need to run.
