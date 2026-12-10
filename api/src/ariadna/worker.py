from ariadna import jobs

HANDLERS: dict[str, jobs.Handler] = {}

if __name__ == "__main__":
    jobs.run(HANDLERS)
