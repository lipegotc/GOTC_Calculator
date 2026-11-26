from decimal import Decimal

import streamlit as st
from babel import Locale, UnknownLocaleError
from babel.numbers import NumberFormatError, format_decimal, parse_decimal


_browser_language = st.components.v2.component(
    "gotc_browser_language",
    js="""
    export default function({ data, setStateValue }) {
        const language = navigator.language;
        if (language && language !== data) setStateValue("language", language);
    }
    """,
)


class LocalizedNumbers:
    def __init__(self):
        result = _browser_language(
            key="arena_browser_language",
            default={"language": ""},
            data=st.session_state.get("arena_browser_language", {}).get("language", ""),
            on_language_change=lambda: None,
        )
        self.language = result.language or "en-US"
        try:
            self.locale = Locale.parse(self.language, sep="-")
        except (UnknownLocaleError, ValueError):
            self.locale = Locale.parse("en_US")
        self.has_errors = False

    def format(self, value):
        return format_decimal(value, locale=self.locale, decimal_quantization=False)

    def input(self, label, *, key, value, min_value=None, whole=False, disabled=False, help=None):
        key = f"{key}_{self.locale}"
        default = "" if value is None else self.format(value)

        def parse(text):
            number = parse_decimal(text.strip(), locale=self.locale, strict=True)
            if not number.is_finite():
                raise ValueError("Enter a finite number.")
            if whole and number != number.to_integral_value():
                raise ValueError("Enter a whole number.")
            if min_value is not None and number < min_value:
                raise ValueError(f"Enter {self.format(min_value)} or more.")
            return number

        def normalize():
            text = st.session_state[key]
            try:
                formatted = self.format(parse(text))
                if formatted != text:
                    st.session_state[key] = formatted
            except (NumberFormatError, ValueError):
                pass

        text = st.text_input(
            label, value=default, key=key, on_change=normalize, disabled=disabled, help=help
        )
        if disabled:
            return value
        if not text.strip() and value is None:
            return None
        try:
            number = parse(text)
        except (NumberFormatError, ValueError) as exc:
            message = str(exc)
            if isinstance(exc, NumberFormatError):
                example = self.format(1234 if whole else Decimal("1234.56"))
                message = f"Enter a number in this format: {example}"
            st.error(message)
            self.has_errors = True
            return None
        return int(number) if whole else float(number)
