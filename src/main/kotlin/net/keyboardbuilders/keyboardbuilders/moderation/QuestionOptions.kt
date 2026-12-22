package net.keyboardbuilders.keyboardbuilders.moderation

/** One numbered candidate in a question's body, with the button that picks it. */
data class QuestionOption(val choice: Choice, val caption: String, val body: String)

/** A question's body cut at its numbered headings; [others] are the buttons no option holds. */
data class QuestionParts(val intro: String, val options: List<QuestionOption>, val others: List<Choice>)

/** The bot's candidate heading: `### 1 — alt text: ...` (intake_ask's photo and board questions). */
private val OPTION_HEADING = Regex("""^### (\d+) — (.*)$""")

/**
 * Splits the candidates out so each can sit beside its own button, instead of eleven
 * photos above eleven bare numbers. Any heading without a button of its number, and the
 * body is shown whole as before.
 */
internal fun splitOptions(body: String, choices: List<Choice>): QuestionParts {
    val whole = QuestionParts(body, emptyList(), choices)
    val lines = body.lines()
    val starts = lines.indices.filter { OPTION_HEADING.matches(lines[it]) }
    if (starts.isEmpty()) return whole
    val byReply = choices.associateBy { it.reply }
    val options = starts.mapIndexed { i, start ->
        val (number, caption) = OPTION_HEADING.find(lines[start])!!.destructured
        val choice = byReply[number] ?: return whole
        val end = starts.getOrNull(i + 1) ?: lines.size
        QuestionOption(choice, caption.replace("`", "").trim(), lines.subList(start + 1, end).joinToString("\n"))
    }
    val held = options.map { it.choice.reply }.toSet()
    return QuestionParts(
        lines.subList(0, starts.first()).joinToString("\n"),
        options,
        choices.filter { it.reply !in held },
    )
}
