"""Fictional log lines used by the ``grep`` demo and CLI.

Every line is invented: fictional services, hosts, users and
timestamps, written for this project only.  No real log data.
"""

LOGS: tuple[str, ...] = (
    "2026-12-01T08:14:02Z api-gateway INFO request id=4821 user=ayesha status=200 latency=41ms",
    "2026-12-01T08:14:03Z api-gateway ERROR request id=4822 user=bilal status=500 latency=812ms",
    "2026-12-01T08:14:05Z auth-service WARN login failed user=sara attempts=3 ip=10.0.4.19",
    "2026-12-01T08:15:11Z db-primary INFO checkpoint complete wal=1842 duration=2s",
    "2026-12-01T08:16:40Z api-gateway ERROR request id=4830 user=omar status=502 latency=1204ms",
    "2026-12-01T08:17:22Z cache-node INFO evicted 128 keys memory=71%",
    "2026-12-01T08:18:09Z auth-service INFO login ok user=ayesha ip=10.0.4.7",
    "2026-12-01T08:19:31Z worker-queue WARN job retry id=991 delay=30s",
    "2026-12-01T08:20:00Z api-gateway ERROR request id=4841 user=sara status=500 latency=955ms",
    "2026-12-01T08:21:45Z db-primary WARN slow query duration=4.2s table=orders",
    "2026-12-01T08:22:18Z api-gateway INFO request id=4844 user=chen status=200 latency=38ms",
    "2026-12-01T08:23:52Z auth-service ERROR login failed user=omar attempts=5 ip=10.0.4.31",
    "2026-12-01T08:24:10Z worker-queue INFO job done id=992 duration=11s",
    "2026-12-01T08:25:37Z cache-node ERROR connection refused host=redis-2 port=6379",
    "2026-12-01T08:26:03Z api-gateway INFO request id=4850 user=bilal status=201 latency=52ms",
)
