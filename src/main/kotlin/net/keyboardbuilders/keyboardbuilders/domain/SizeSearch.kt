package net.keyboardbuilders.keyboardbuilders.domain

/**
 * The search box's size grammar (owner, 2026-12-02): `65%`, `TKL`, `full size`. The whole
 * box must be one, as with the layout shorthand, so `kuro65` stays a name search; and a
 * bare `65` needs its `%`, since a number alone is as likely a key count or a name.
 */
fun parseSizeQuery(raw: String): LayoutSize? {
    val text = raw.trim().lowercase().replace(Regex("""\s+"""), " ")
    PERCENT.matchEntire(text)?.let { m ->
        return when (val n = m.groupValues[1]) {
            "80", "87" -> LayoutSize.Tkl
            else -> LayoutSize.entries.firstOrNull { it.token == n }
        }
    }
    return NAMES[text]
}

private val PERCENT = Regex("""(\d+) ?%""")

private val NAMES = mapOf(
    "tkl" to LayoutSize.Tkl,
    "tenkeyless" to LayoutSize.Tkl,
    "full size" to LayoutSize.Full,
    "fullsize" to LayoutSize.Full,
    "full-size" to LayoutSize.Full,
    "1800" to LayoutSize.NinetySix,
)
