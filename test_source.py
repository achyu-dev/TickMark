"""Manual test script for source verification."""

from services.source_service import run_source_verification

text = """
According to the World Health Organization (WHO, 2023), global obesity rates
have tripled since 1975. A study published in Nature Medicine (Johnson et al., 2022)
confirmed these findings across 195 countries. Reuters reported on March 2024
that governments are now investing $2 billion in preventive healthcare.
See full data at https://www.who.int/health-topics/obesity and
https://www.nature.com/articles/obesity-study-2022.

Some analysts on Reddit suggest alternative theories, though these remain
unverified. The WHO report [1] was cross-referenced with CDC data [2].
"""

result = run_source_verification(text)

print(f"\n{'=' * 50}")
print(f"PARAMETER: {result['parameter']}")
print(f"FINAL SCORE: {result['score']}")
print(f"{'=' * 50}")

print(f"\nSOURCES FOUND ({len(result['sources_found'])}):")
for s in result["sources_found"]:
    print(f"  → {s}")

print("\nSUB-PARAMETER BREAKDOWN:")
for s in result["sub_scores"]:
    print(f"\n  {s['sub_parameter']}")
    print(f"  Score: {s['score']}  |  Weight: {s['weight']}  |  Contribution: {s['weighted']}")
    print(f"  Reasoning: {s['reasoning']}")
