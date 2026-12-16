# Chapter 11: Clusters and job queues

*High Performance Python, 3rd edition. Code: [11_clusters](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/11_clusters)*

A cluster is a group of computers working on one problem. This chapter is mostly about judgment: when a cluster is worth what it costs to run, what goes wrong, and which designs and tools keep it manageable. The examples are IPython Parallel for research work, message queues for production pipelines, and Docker for reproducible environments.

## Should you build a cluster?

The book's advice is to try everything on one machine first. A larger machine with more RAM and cores (vertical scaling) is often cheaper than maintaining several small ones, and needs no changes to your code. Chapter 12's memory techniques can also keep a problem on one machine.

A cluster makes sense when:

- one machine cannot hold the data or finish the work in time, even after optimizing
- the service must survive a machine failing or a whole region going offline
- you already have idle machines you can use

It brings costs:

- Communication between machines is far slower than within one, so the work must split into pieces that rarely talk to each other.
- Machines fail. Disks, network cards, power supplies and RAM fail, and with enough machines something is always broken. Each one also has to be patched and kept on the right software version.
- When workers go down, a queue of jobs builds up. You need enough spare capacity to catch up afterwards.
- You need a written, tested plan for restarting the system, because the failure that needs it will come at a bad time.

The book's view is that system administration, more than hardware, is the main cost.

### Two failures to learn from

Knight Capital (2012). Engineers deployed new trading code to eight servers but missed one. The new code reused a flag that, on the eighth server, still switched on an old, unused routine. Within 45 minutes the firm had lost about $460 million and needed rescue funding. The lessons the book draws: remove dead code instead of leaving it switched off, use a deployment checklist, have a second person review deployments, and make it possible to stop the system quickly.

Skype (December 2010). Overloaded servers sent delayed responses that crashed one version of the Windows client, which about 40% of all Skype users were running. Roughly a quarter to a third of the "supernodes," the clients that held the peer-to-peer network together, went offline with it. As users restarted, the reconnection traffic overloaded the remaining supernodes, and the service was down for about a day. The lessons: test how failures spread, plan how a system restarts under load, and avoid every node depending on the same piece of software.

## Kinds of cluster

- An ad hoc cluster of old office machines is cheap to start but uses a lot of power per unit of work. One modern machine often beats several old ones.
- Cloud machines (AWS, Azure, Google Cloud) take hardware care off your hands, scale up and down, and offer cheap spot instances that can be taken away at short notice.
- Custom clusters, such as research HPC systems, use fast interconnects like InfiniBand and add GPU or high-memory nodes.
- Volunteer computing (the BOINC style) uses machines that join and leave at will, with central coordination.

## How cluster software is organized

| Pattern | How it works | Good for |
|---|---|---|
| Job queue | producers push jobs; workers pull one, process it, store the result or push to another queue | batch jobs, uneven work, scaling workers up and down |
| Publish/subscribe | publishers write to topics; every subscribing group gets a copy | event streams that several systems consume |
| Message passing (MPI) | processes send messages directly to each other | tightly coupled scientific computing |

## IPython Parallel

IPython Parallel is the book's quick route to a cluster from a notebook. Start engines (worker processes) locally or on other machines, connect a client, and call functions on them:

```bash
ipcluster start -n 4
```

```python
import ipyparallel as ipp
from ipyparallel import require

@require("random")                  # import random on each engine before running
def estimate_nbr_points_in_quarter_circle(nbr_estimates):
    nbr_trials_in_quarter_unit_circle = 0
    for _ in range(int(nbr_estimates)):
        x = random.uniform(0, 1)
        y = random.uniform(0, 1)
        nbr_trials_in_quarter_unit_circle += x * x + y * y <= 1.0
    return nbr_trials_in_quarter_unit_circle

c = ipp.Client()
dview = c[:]                        # a "direct view" of every engine
counts = dview.apply_sync(estimate_nbr_points_in_quarter_circle, 1e8)
pi_estimate = sum(counts) * 4 / (len(counts) * 1e8)
```

In the book's run, 4 engines estimated pi from 400 million darts in about 24 seconds.

- `dview.push({"name": value})` and `dview.pull("name")` move variables to and from every engine.
- `dview.execute("import numpy")` runs code on every engine.
- A load-balanced view, `c.load_balanced_view()`, sends each task to the next free engine.
- Engines can run on remote machines over SSH, on batch schedulers such as Slurm, or with MPI.

It suits interactive research. It is not a production job system: there is no persistence, and recovering from failures is up to you.

## Message queues for production

A message broker sits between the producers of work and the workers, and absorbs differences in their speed. Questions to ask about any queue before you rely on it:

- What happens when the queue fills up? Does it block producers, drop messages, or run out of memory?
- What happens to queued messages when the broker restarts or its machine dies? Are they on disk, and replicated?
- Does a worker acknowledge each message after it finishes? If a worker dies halfway, the message should be delivered again. That means it may be processed twice, so make workers idempotent: processing a message twice must leave the same result as processing it once.
- Is delivery at-least-once (possible duplicates) or at-most-once (possible losses)?
- Can old messages be kept and replayed?

### Publish/subscribe

Publishers write to a topic. Each subscribing consumer group gets every message, and within a group each message goes to only one consumer, which spreads the load. Consumers can be added or removed, and stages can be chained: read from topic A, transform, write to topic B.

### Tools

| Tool | What it is |
|---|---|
| RabbitMQ | a mature message broker (AMQP) with flexible routing and acknowledgements |
| Apache Kafka | a replicated, persistent log; very high throughput, consumers can replay from any point |
| Redis | an in-memory store whose lists and streams are often used as simple queues |
| ZeroMQ | a messaging library with no broker, used inside Jupyter for kernel communication |
| Celery | a Python task queue that runs functions on workers, using RabbitMQ or Redis as the broker |
| Airflow, Luigi | schedulers for DAGs of batch jobs with dependencies and retries |
| AWS SQS | a managed queue service, with nothing to run yourself |

The book recommends one of these over a home-made queue, because their failure handling has been tested by many users.

## Docker

Clusters make "it works on my machine" much worse, because every worker has to have the same libraries. A container image packages your code with its exact dependencies.

### Performance

On Linux, a container is an ordinary process with isolation (namespaces and cgroups), so CPU-bound code runs at about native speed. In the book's test, the NumPy diffusion benchmark took 0.859 s on the host and 0.842 s in Docker. On macOS and Windows, Linux containers run inside a virtual machine, so file access and networking can be slower.

Things that do cost performance:

- A large build context slows every build. Use `.dockerignore` to leave out data and virtual environments.
- The layered filesystem is slower for heavy writes. Use volumes or bind mounts for data.
- Docker's default bridge network adds a little latency. `--network host` removes it on Linux.
- CPU and memory limits (`--cpus`, `--memory`) are enforced through cgroups. Many libraries size their thread pools by the host's core count, not the container's limit, and then compete for too few cores.
- GPUs need the NVIDIA Container Toolkit and `docker run --gpus all`. Older guides mention `nvidia-docker`, which it replaced.

### A Dockerfile for numerical code

The book's file:

```dockerfile
FROM python:3.12-slim

WORKDIR /usr/src/app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["python", "./diffusion_numpy_memory2.py"]
```

Copying `requirements.txt` and installing before copying the code means Docker caches the dependency layer. Editing code then rebuilds only the last layers. Pin versions in `requirements.txt` so a rebuild next month gives the same environment.

Tag images with a version or commit hash as well as `latest`, and push them to a registry (Docker Hub, Amazon ECR, GitHub Container Registry) so every machine runs the same image. An old image lets you rerun an old benchmark exactly when you are hunting a regression. An orchestrator such as Kubernetes then schedules containers across machines and restarts failed ones.

## Takeaways

1. Scale up one machine, and use the memory techniques of chapter 12, before you build a cluster.
2. Plan for failure: written restart procedures, deployment checklists, and spare capacity to catch up.
3. Use an established broker, and make workers idempotent so redelivered messages do no harm.
4. IPython Parallel is a quick start for research. Production pipelines need a real queue.
5. Containers cost almost nothing in CPU speed on Linux and make every worker's environment the same.

## Try it

Build the book's Docker image from `11_clusters/docker` and time `diffusion_numpy_memory2.py` inside and outside the container. Then run it with `--cpus 1` and check whether NumPy's thread count follows the limit, by setting `OMP_NUM_THREADS` and comparing the times.

## Self-check

1. A worker crashes after processing a message but before acknowledging it. What happens, and what must the worker code allow for?
2. Why can 20 old desktop machines lose to one new server?
3. Why copy `requirements.txt` before the rest of the code in a Dockerfile?
4. What did the Knight Capital failure have to do with dead code?

Answers: (1) the broker delivers the message again, so the work runs twice and must be idempotent; (2) per unit of work they use more power, more administration and more communication, and each is much slower; (3) so the dependency layer is cached and code changes do not reinstall everything; (4) a reused flag switched on an old routine that was still in the code on the one server that had not been updated.
