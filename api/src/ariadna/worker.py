from ariadna import drive_connector, github_connector, jobs, telemetry

HANDLERS: dict[str, jobs.Handler] = {
    github_connector.SYNC_INSTALLATION: github_connector.sync_installation,
    github_connector.SYNC_REPOSITORY: github_connector.sync_repository,
    github_connector.SYNC_ACCESS: github_connector.sync_access,
    drive_connector.SYNC_CONNECTION: drive_connector.sync_connection,
    drive_connector.SYNC_ACCOUNT: drive_connector.sync_account,
    drive_connector.SYNC_ACCESS: drive_connector.sync_access,
}

SCHEDULERS: list[jobs.Scheduler] = [
    github_connector.schedule_reconciliations,
    drive_connector.schedule_reconciliations,
    drive_connector.schedule_access_checks,
    jobs.purge_finished,
]

if __name__ == "__main__":
    telemetry.start("ariadna-worker")
    jobs.run(HANDLERS, SCHEDULERS)
