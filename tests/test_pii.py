from guardrail.pii import redact, redact_with_values, restore


def test_masks_each_type():
    text, found = redact("mail a.b@gmail.com, call (212) 555-0198, SSN 123-45-6789, card 4111 1111 1111 1111")
    assert found == ["CARD", "EMAIL", "PHONE", "SSN"]
    assert "gmail" not in text and "555" not in text and "6789" not in text and "4111" not in text


def test_invalid_card_numbers_and_small_numbers_stay():
    assert redact("order 1234 5678 9012 3456 shipped")[1] == []          # fails the Luhn check
    assert redact("room 4120 at 3 pm with 25 students")[1] == []


def test_restore_puts_values_back_in_order():
    clean, _, values = redact_with_values("a@x.com then b@y.org")
    assert clean == "[EMAIL] then [EMAIL]"
    assert restore("first [EMAIL], second [EMAIL]", values) == "first a@x.com, second b@y.org"