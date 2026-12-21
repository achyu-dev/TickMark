"""Entry point for the VeritasAI trust pipeline."""

from pathlib import Path

from trust_pipeline.parsers.pdf_parser import PDFParser
from trust_pipeline.scoring.trustworthiness_engine import (
    TrustworthinessEngine,
)


def main() -> None:
    """Run the VeritasAI trustworthiness pipeline on a sample PDF."""
    pdf_path = Path("data/input/1.pdf")

    print("=" * 70)
    print("VERITAS AI TRUSTWORTHINESS PIPELINE")
    print("=" * 70)

    # ----------------------------------
    # Parse Document
    # ----------------------------------

    print("\nLoading document...")

    parser = PDFParser()

    document = parser.parse(pdf_path)

    print("✓ Document Loaded")

    print(f"Pages : {len(document.pages)}")

    # ----------------------------------
    # Select Evaluators
    # ----------------------------------

    enabled = [
        "factual_accuracy",
        "source_existence",
        "source_reliability",
        "consistency",
        "temporal_validity",
        "domain_alignment",
    ]

    # Any values work.
    # They will be normalized automatically.

    weights = {
        "factual_accuracy": 0.30,
        "source_existence": 0.15,
        "source_reliability": 0.15,
        "consistency": 0.15,
        "temporal_validity": 0.10,
        "domain_alignment": 0.15,
    }

    # ----------------------------------
    # Run Engine
    # ----------------------------------

    print("\nRunning Trustworthiness Engine...")

    engine = TrustworthinessEngine()

    result = engine.evaluate(
        document=document,
        enabled=enabled,
        weights=weights,
    )

    # ----------------------------------
    # Print Results
    # ----------------------------------

    print("\n")

    print("=" * 70)
    print("FINAL TRUSTWORTHINESS REPORT")
    print("=" * 70)

    print()

    print(f"Overall Trustworthiness : {result.final_score:.3f}")

    print()

    print("-" * 70)

    print("Parameter Scores")

    print("-" * 70)

    for parameter in result.parameters:
        print(f"{parameter.name:25}{parameter.score:.3f}   (Weight={parameter.normalized_weight:.2f})")

    print()

    print("-" * 70)

    print("Summary")

    print("-" * 70)

    for key, value in result.summary.items():
        print(f"{key:30}: {value}")

    print()

    print("-" * 70)

    print("Recommendations")

    print("-" * 70)

    if result.recommendations:
        for recommendation in result.recommendations:
            print(f"• {recommendation}")

    else:
        print("No recommendations.")

    print()

    print("=" * 70)


if __name__ == "__main__":
    main()
