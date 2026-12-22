import shutil
from datetime import datetime
from pathlib import Path


class ReportUtils:
    """Creates and archives timestamped report artifacts."""

    @staticmethod
    def create_timestamp() -> str:
        return datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")

    @classmethod
    def create_allure_report_paths(
        cls,
        report_dir: str | Path,
    ) -> tuple[Path, Path]:
        report_root = Path(report_dir)
        timestamp = cls.create_timestamp()
        allure_root = report_root / f"allure-{timestamp}"
        results_dir = allure_root / "results"
        report_output_dir = allure_root / "report"
        results_dir.mkdir(parents=True, exist_ok=True)
        report_output_dir.mkdir(parents=True, exist_ok=True)
        return results_dir, report_output_dir

    @classmethod
    def archive_previous_reports(
        cls,
        report_dir: str | Path,
        archive_dir: str | Path,
        active_report_dirs: tuple[str, ...] = ("pytest",),
        preserved_dirs: tuple[str, ...] = (),
    ) -> Path | None:
        report_root = Path(report_dir)
        archive_root = Path(archive_dir)
        preserved_paths = {
            (report_root / relative_dir).resolve() for relative_dir in preserved_dirs
        }

        report_root.mkdir(parents=True, exist_ok=True)
        archive_root.mkdir(parents=True, exist_ok=True)
        artifacts = [
            artifact
            for artifact in report_root.iterdir()
            if artifact.resolve() != archive_root.resolve()
            and artifact.resolve() not in preserved_paths
        ]

        if not artifacts:
            for relative_dir in active_report_dirs:
                (report_root / relative_dir).mkdir(parents=True, exist_ok=True)
            return None

        timestamp = cls.create_timestamp()
        run_archive = archive_root / f"allure-{timestamp}"
        run_archive.mkdir(parents=True, exist_ok=False)

        for artifact in artifacts:
            shutil.move(str(artifact), str(run_archive / artifact.name))

        for relative_dir in active_report_dirs:
            (report_root / relative_dir).mkdir(parents=True, exist_ok=True)

        return run_archive
