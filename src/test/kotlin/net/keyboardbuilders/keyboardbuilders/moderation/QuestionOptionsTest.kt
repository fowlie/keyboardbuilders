package net.keyboardbuilders.keyboardbuilders.moderation

import org.junit.jupiter.api.Test
import kotlin.test.assertEquals

class QuestionOptionsTest {

    private val numbered = listOf(Choice("1", "1"), Choice("2", "2"), Choice("none", "None of these"))

    @Test
    fun `each numbered heading becomes an option holding its own button and text`() {
        val body = """
            **Which photo shows AONAMI?**

            ### 1 — alt text: “Aōnami PCB”

            ![1](https://example.com/1.jpg)

            ### 2 — file `a.jpg`, not in the README

            ![2](https://example.com/2.jpg)
        """.trimIndent()

        val parts = splitOptions(body, numbered)

        assertEquals("**Which photo shows AONAMI?**", parts.intro.trim())
        assertEquals(listOf("1", "2"), parts.options.map { it.choice.reply })
        assertEquals("alt text: “Aōnami PCB”", parts.options[0].caption)
        assertEquals("file a.jpg, not in the README", parts.options[1].caption, "no Markdown left in a caption")
        assertEquals("![2](https://example.com/2.jpg)", parts.options[1].body.trim())
        assertEquals(listOf("none"), parts.others.map { it.reply })
    }

    @Test
    fun `a body without numbered headings stays whole, with every button`() {
        val yesNo = listOf(Choice("y", "Yes"), Choice("n", "No"))
        val parts = splitOptions("**Is it a keyboard?**\n\nCreated 2026-11-01", yesNo)

        assertEquals("**Is it a keyboard?**\n\nCreated 2026-11-01", parts.intro)
        assertEquals(emptyList(), parts.options)
        assertEquals(yesNo, parts.others)
    }

    @Test
    fun `a heading whose number is not a button leaves the body whole`() {
        val parts = splitOptions("Pick one\n\n### 3 — three\n\ntext", numbered)

        assertEquals(emptyList(), parts.options)
        assertEquals(numbered, parts.others)
    }
}
