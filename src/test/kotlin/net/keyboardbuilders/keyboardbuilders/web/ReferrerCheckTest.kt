package net.keyboardbuilders.keyboardbuilders.web

import org.junit.jupiter.api.BeforeEach
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get
import kotlin.test.assertFalse
import kotlin.test.assertTrue

/** Analytics counts a view unless it claims our own page as referrer from an unseen address. */
@SpringBootTest(properties = [
    "keyboardbuilders.analytics=https://stats.example.net/",
    "keyboardbuilders.analytics-website-id=0d1f5e2a-site",
])
@AutoConfigureMockMvc
class ReferrerCheckTest {

    @Autowired lateinit var mockMvc: MockMvc
    @Autowired lateinit var visitors: KnownVisitors

    @BeforeEach fun clear() = visitors.reset()

    private fun counted(path: String, ip: String, referer: String? = null): Boolean =
        "data-website-id" in mockMvc.get(path) {
            with { it.remoteAddr = ip; it }
            if (referer != null) header("Referer", referer)
        }.andReturn().response.contentAsString

    @Test
    fun `the counter is Umami's script, naming this site`() {
        val html = mockMvc.get("/designs") { with { it.remoteAddr = "203.0.113.9"; it } }
            .andReturn().response.contentAsString
        assertTrue(
            """<script defer src="https://stats.example.net/script.js" data-website-id="0d1f5e2a-site"></script>""" in html
        )
    }

    @Test
    fun `a view with no referrer is counted`() {
        assertTrue(counted("/designs", "203.0.113.1"))
    }

    @Test
    fun `a view from another site is counted`() {
        assertTrue(counted("/designs?body=split", "203.0.113.2", "https://www.google.com/"))
    }

    @Test
    fun `a view claiming to come from our own page, from an address never seen, is not counted`() {
        assertFalse(counted("/designs?body=split", "203.0.113.3", "https://keyboardbuilders.net/designs"))
    }

    @Test
    fun `clicking through the site is counted`() {
        assertTrue(counted("/designs", "203.0.113.4"))
        assertTrue(counted("/designs?body=split", "203.0.113.4", "https://keyboardbuilders.net/designs"))
    }

    @Test
    fun `an IPv6 visitor whose address changes within its network is still known`() {
        assertTrue(counted("/designs", "2001:db8:1:2:aaaa::1"))
        assertTrue(counted("/designs?body=split", "2001:db8:1:2:bbbb::7", "https://keyboardbuilders.net/designs"))
    }
}
