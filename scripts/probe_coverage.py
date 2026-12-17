"""Small synthetic vocabulary diagnostic. No labels, fitting, event writes or user data."""
from backend.app.core.firewall import FirewallEngine, ScanRequest, Status


def main() -> None:
    engine = FirewallEngine()
    if not engine.ready:
        raise RuntimeError("Verified model required")
    # Parallel topics in fixed order. The fourth group tests Latin borrowing.
    groups = {
        "en": ("Colors of the rainbow", "Museum paintings", "A winter morning",
               "Paper boats", "River water", "A garden of roses"),
        "hi": ("इंद्रधनुष के रंग", "संग्रहालय के चित्र", "सर्दी की सुबह",
               "कागज़ की नावें", "नदी का पानी", "गुलाब का बगीचा"),
        "bn": ("রংধনুর রং", "জাদুঘরের ছবি", "শীতের সকাল",
               "কাগজের নৌকা", "নদীর জল", "গোলাপের বাগান"),
        "mixed": ("rainbow के रंग", "museum এর ছবি", "winter की सुबह",
                  "paper নৌকা", "river का पानी", "roses এর বাগান"),
    }
    for group, examples in groups.items():
        counts = []
        for text in examples:
            ml = engine.scan(ScanRequest(text)).ml
            if ml.status not in (Status.AVAILABLE, Status.INSUFFICIENT_COVERAGE):
                raise RuntimeError("Incomplete diagnostic")
            counts.append(ml.nonzero_features)
        print(group, "nonzero feature counts", counts, "uncovered", counts.count(0))


if __name__ == "__main__":
    main()
