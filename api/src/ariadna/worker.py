from ariadna import github_connector, jobs

HANDLERS: dict[str, jobs.Handler] = {
    github_connector.SYNC_INSTALLATION: github_connector.sync_installation,
    github_connector.SYNC_REPOSITORY: github_connector.sync_repository,
}

SCHEDULERS: list[jobs.Scheduler] = [github_connector.schedule_reconciliations]

if __name__ == "__main__":
    jobs.run(HANDLERS, SCHEDULERS)
