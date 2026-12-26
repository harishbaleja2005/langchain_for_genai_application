from fee_tool import calculate_fee


def run_tests():
    # Test 1: Python & Data Science (6000/mo), 1 month, 0 siblings -> 0% discount = 6000
    assert calculate_fee("Python & Data Science", 1, 0) == 6000, "Test 1 failed"

    # Test 2: Python & Data Science (6000/mo), 4 months, 0 siblings -> 5% discount (24000 * 0.95 = 22800)
    assert calculate_fee("Python & Data Science", 4, 0) == 22800, "Test 2 failed"

    # Test 3: JEE/NEET Foundation (3500/mo), 2 months, 1 sibling -> 10% discount (7000 * 0.90 = 6300)
    assert calculate_fee("JEE/NEET Foundation", 2, 1) == 6300, "Test 3 failed"

    # Test 4: JEE/NEET Foundation (3500/mo), 6 months, 2 siblings -> 15% discount (21000 * 0.85 = 17850)
    assert calculate_fee("JEE/NEET Foundation", 6, 2) == 17850, "Test 4 failed"

    # Test 5: Spoken English & Interview Prep (4750/mo), 3 months, 1 sibling -> 15% discount (14250 * 0.85 = 12112.5 -> 12112)
    assert calculate_fee("Spoken English & Interview Prep", 3, 1) == 12112, "Test 5 failed"

    print("All 5 assert tests in test_fee_tool.py passed!")
    print("  1. Python & Data Science, 1m, 0 siblings -> Rs 6,000")
    print("  2. Python & Data Science, 4m, 0 siblings -> Rs 22,800")
    print("  3. JEE/NEET Foundation, 2m, 1 sibling    -> Rs 6,300")
    print("  4. JEE/NEET Foundation, 6m, 2 siblings   -> Rs 17,850")
    print("  5. Spoken English, 3m, 1 sibling         -> Rs 12,112")


if __name__ == "__main__":
    run_tests()
