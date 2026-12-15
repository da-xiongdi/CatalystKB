"""Offline single-page admission guard; it never navigates or downloads."""
from dataclasses import dataclass


@dataclass(frozen=True)
class PageSnapshot:
    url: str
    doi: str
    access_label: str
    oa_label: str
    pdf_control_visible: bool
    blocked: bool = False


class OnePageGuard:
    """Admit one manually loaded ScienceDirect page, then hard-stop on ambiguity."""

    def __init__(self):
        self.stopped = False
        self.navigation_count = 0

    def inspect(self, page: PageSnapshot) -> bool:
        if self.stopped:
            return False
        self.navigation_count += 1  # counts supplied page observations, never browser navigation
        valid = (
            page.url.startswith("https://www.sciencedirect.com/science/article/")
            and page.doi == "10.1016/j.apcatb.2026."
            and page.access_label == "institution access confirmed"
            and page.oa_label == "non-OA publisher version"
            and page.pdf_control_visible
            and not page.blocked
        )
        if not valid:
            self.stopped = True
            return False
        return True


def _self_test():
    good = PageSnapshot(
        "https://www.sciencedirect.com/science/article/pii/synthetic",
        "10.1016/j.apcatb.2026.", "institution access confirmed",
        "non-OA publisher version", True,
    )
    guard = OnePageGuard()
    assert guard.inspect(good) is True
    assert guard.navigation_count == 1

    challenge = PageSnapshot(good.url, good.doi, "challenge", good.oa_label, True, True)
    guard = OnePageGuard()
    assert guard.inspect(challenge) is False
    assert guard.stopped is True
    assert guard.inspect(good) is False  # no next item without a new run/resume action
    assert guard.navigation_count == 1

    ambiguous_oa = PageSnapshot(good.url, good.doi, good.access_label, "unknown", True)
    guard = OnePageGuard()
    assert guard.inspect(ambiguous_oa) is False
    assert guard.stopped is True
    print("synthetic guard: 3 assertions passed; network/navigation/download calls: 0")


if __name__ == "__main__":
    _self_test()
