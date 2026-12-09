package net.keyboardbuilders.keyboardbuilders.web

import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get
import kotlin.test.assertTrue

/**
 * The top of a design page (owner, 2026-12-09): the way to the files, and to a kit where
 * one is sold, comes before the picture -- getting the board is what the visit is for.
 */
@SpringBootTest
@AutoConfigureMockMvc
class DesignPageHeadTest {

    @Autowired lateinit var mockMvc: MockMvc

    private fun head(slug: String): String =
        mockMvc.get("/designs/$slug").andReturn().response.contentAsString
            .substringAfter("<h1>").substringBefore("""class="hero""")

    @Test
    fun `the files are one press away, before the photo`() {
        val head = head("sweep-2")
        assertTrue(Regex("""<a class="get get-files" href="https://github\.com/davidphilipbarr/sweep"[^>]*>Get the files""").containsMatchIn(head), head)
    }

    /** Aurora's repo holds firmware and docs; splitkb does not publish the board. */
    @Test
    fun `a design whose PCB files are not published links to its project instead`() {
        val head = head("aurora-corne")
        assertTrue(Regex("""<a class="get get-project" href="https://github\.com/splitkb/aurora"[^>]*>See the project""").containsMatchIn(head), head)
    }

    @Test
    fun `a kit on sale sits beside the files`() {
        val head = head("sweep-2")
        assertTrue(Regex("""<a class="get get-buy" href="[^"]+"[^>]*>Kit at 42\. Keebs""").containsMatchIn(head), head)
    }

    @Test
    fun `the page links to its place in the family tree`() {
        assertTrue("""href="/designs/graph?design=sweep-2">See it in the family tree""" in head("sweep-2"))
    }
}
