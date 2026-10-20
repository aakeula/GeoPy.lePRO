"""Explicit SYNTHETIC monitoring fixture, never seeded into a live project."""


def point(project_id, name):
    return dict(
        point_id="SYN-" + name,
        linked_type="project",
        linked_id=project_id,
        link_source="SYNTHETIC project register",
        location="SYN local point " + name,
        crs="SYN local Cartesian",
        datum="SYN benchmark",
        benchmark="SYN-BM1",
        benchmark_stability="unverified",
        instrument_type="SYN scalar level reading",
        quantity="settlement",
        unit="mm",
        sign="positive_down",
        precision=0.1,
        state="installed",
        series_id="SYN-series-" + name,
        installation_date="2026-10-01",
        responsible_person="SYN responsible person",
        purpose="SYNTHETIC VERIFICATION ONLY",
        calibration_status="pending",
        attachment_ids=[],
        schedule=dict(start_at="2026-10-01T00:00:00Z", interval_hours=48, tolerance_hours=1),
    )


def seed(api, author):
    if api.repository.read_record("project").payload.get("synthetic") is not True or api.records():
        from geopy_lepro.application.projects.contracts import ProjectError

        raise ProjectError("Use an empty, explicitly synthetic monitoring project")
    points = [
        api.save("point", point(api.repository.project_id, name), author) for name in ("A", "B")
    ]
    observations, baselines = [], []
    for p, values in zip(points, ((100, 106, 109), (20, 22, 23)), strict=True):
        for i, (time, value) in enumerate(
            zip(
                ("2026-10-01T00:00:00Z", "2026-10-03T00:00:00Z", "2026-10-04T12:00:00Z"),
                values,
                strict=True,
            )
        ):
            o = api.save(
                "observation",
                dict(
                    point_key=p.key,
                    series_id=p.payload["series_id"],
                    timestamp=time,
                    reading=value,
                    unit="mm",
                    observer="SYN observer",
                    source="SYNTHETIC hand arithmetic fixture",
                    quality="good",
                    notes="Not field validation",
                    reference_datum="SYN benchmark",
                    attachment_ids=[],
                ),
                author,
            )
            observations.append(o)
            if i == 0:
                baselines.append(
                    api.save(
                        "baseline",
                        dict(
                            observation_key=o.key,
                            version="SYN baseline1",
                            source="SYN selected initial reading",
                            stability_assumption="Unverified SYN benchmark; no stability claim",
                        ),
                        author,
                    )
                )
    threshold = api.save(
        "threshold",
        dict(
            version="SYN alert1",
            metric="change",
            unit="m",
            direction="greater",
            value=0.005,
            inclusive=True,
            time_window="selected_baseline",
            source="SYN illustrative limit only; NOT universal",
            responsible_engineer="SYN responsible person",
            response="SYN investigate reading and benchmark evidence",
            level="alert",
            point_keys=[points[0].key],
            baseline_keys=[baselines[0].key],
            attachment_ids=[],
        ),
        author,
    )
    config = api.save(
        "configuration",
        dict(
            version="SYN processing1",
            purpose="SYNTHETIC VERIFICATION",
            automatic=False,
            interval_minutes=5,
            baseline_keys=[b.key for b in baselines],
            threshold_keys=[threshold.key],
            comparisons=[dict(a=points[0].key, b=points[1].key)],
        ),
        author,
    )
    return dict(
        points=points,
        observations=observations,
        baselines=baselines,
        threshold=threshold,
        configuration=config,
        as_of="2026-10-05T12:00:00Z",
    )
