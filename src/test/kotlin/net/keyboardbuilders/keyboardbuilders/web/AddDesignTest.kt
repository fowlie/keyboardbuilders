package net.keyboardbuilders.keyboardbuilders.web

import net.keyboardbuilders.keyboardbuilders.moderation.githubRepo
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc
import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf
import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.oauth2Login
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get
import org.springframework.test.web.servlet.post
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Anyone signed in adds a design by its GitHub URL; the bot reads it, a moderator rules. */
@SpringBootTest
@AutoConfigureMockMvc
class AddDesignTest {

    @Autowired lateinit var mockMvc: MockMvc
    @Autowired lateinit var db: JdbcClient

    private val builder = oauth2Login().attributes { it["login"] = "some-builder" }

    @AfterEach fun clear() {
        db.sql("DELETE FROM submission").update()
    }

    private fun add(url: String) = mockMvc.post("/designs/add") {
        with(builder); with(csrf()); param("url", url)
    }

    private fun stored() = db.sql("SELECT repo, by_login FROM submission ORDER BY repo")
        .query { rs, _ -> rs.getString(1) to rs.getString(2) }.list()

    private fun page(query: String = "") = mockMvc.get("/designs/add$query") { with(builder) }
        .andExpect { status { isOk() } }.andReturn().response.contentAsString

    @Test
    fun `a visitor who is not signed in is sent to GitHub`() {
        mockMvc.get("/designs/add").andExpect { redirectedUrl("/oauth2/authorization/github") }
    }

    @Test
    fun `every page's footer links here`() {
        val footer = mockMvc.get("/").andReturn().response.contentAsString.substringAfter("<footer")
        assertTrue("href=\"/designs/add\"" in footer)
    }

    @Test
    fun `the page is one box for a GitHub address`() {
        assertTrue("name=\"url\"" in page(), page())
    }

    @Test
    fun `a GitHub address is stored as owner and repo, and the page says what happens next`() {
        add("https://github.com/someone/new-split").andExpect { redirectedUrl("/designs/add?sent=someone/new-split") }

        assertEquals(listOf("someone/new-split" to "some-builder"), stored())
        assertTrue("someone/new-split" in page("?sent=someone/new-split"))
    }

    @Test
    fun `any address inside the repo, or without https, names the same repo`() {
        assertEquals("a/b", githubRepo("https://github.com/a/b"))
        assertEquals("a/b", githubRepo("github.com/a/b/"))
        assertEquals("A-1/b.kbd", githubRepo("https://www.github.com/A-1/b.kbd.git"))
        assertEquals("a/b", githubRepo("https://github.com/a/b/tree/main/pcb"))
        assertEquals("a/b", githubRepo("  https://github.com/a/b?tab=readme  "))
    }

    @Test
    fun `anything that is not a GitHub repo is refused`() {
        for (bad in listOf("https://gitlab.com/a/b", "https://github.com/a", "not a url",
                           "https://github.com/orgs/x", "https://evilgithub.com/a/b")) {
            assertNull(githubRepo(bad), bad)
        }
        add("https://gitlab.com/a/b").andExpect { status { isBadRequest() } }
        assertEquals(emptyList(), stored())
    }

    @Test
    fun `a repo already on the site points to its page and is not stored`() {
        add("https://github.com/raeedcho/temper").andExpect { redirectedUrl("/designs/add?on-site=temper") }

        assertEquals(emptyList(), stored())
        assertTrue("href=\"/designs/temper\"" in page("?on-site=temper"))
    }

    @Test
    fun `a repo added twice is stored once, whatever its case`() {
        add("https://github.com/someone/new-split")
        add("https://github.com/Someone/New-Split").andExpect { redirectedUrl("/designs/add?waiting=someone/new-split") }

        assertEquals(1, stored().size)
    }

    @Test
    fun `one person adds at most twenty a day`() {
        repeat(20) { db.sql("INSERT INTO submission (repo, by_login) VALUES (?, 'some-builder')").param("x/r$it").update() }

        add("https://github.com/someone/one-more").andExpect { status { isTooManyRequests() } }
    }
}
