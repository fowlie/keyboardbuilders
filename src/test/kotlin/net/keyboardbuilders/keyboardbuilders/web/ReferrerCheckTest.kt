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
@SpringBootTest(properties = ["keyboardbuilders.analytics=https://example.goatcounter.com"])
@AutoConfigureMockMvc
class ReferrerCheckTest {

    @Autowired lateinit var mockMvc: MockMvc
    @Autowired lateinit var visitors: KnownVisitors

    @BeforeEach fun clear() = visitors.reset()

    private fun counted(path: String, ip: String, referer: String? = null): Boolean =
        "data-goatcounter" in mockMvc.get(path) {
            with { it.remoteAddr = ip; it }
            if (referer != null) header("Referer", referer)
        }.andReturn().response.contentAsString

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
    fun `a flood of fresh addresses inside the window cannot grow the map past its cap`() {
        val flood = KnownVisitors.MAX_VISITORS * 3
        for (i in 0 until flood) {
            visitors.referrerPlausible("10.${i shr 16 and 255}.${i shr 8 and 255}.${i and 255}", null)
        }
        // Cleared once on passing the cap, then left alone for the next minute.
        assertTrue(visitors.size <= flood - KnownVisitors.MAX_VISITORS, "size ${visitors.size}")
        val started = System.nanoTime()
        repeat(10_000) { visitors.referrerPlausible("192.0.2.$it", null) }
        val millis = (System.nanoTime() - started) / 1_000_000
        assertTrue(millis < 2_000, "10,000 lookups over the cap took $millis ms")
    }

    @Test
    fun `an IPv6 visitor whose address changes within its network is still known`() {
        assertTrue(counted("/designs", "2001:db8:1:2:aaaa::1"))
        assertTrue(counted("/designs?body=split", "2001:db8:1:2:bbbb::7", "https://keyboardbuilders.net/designs"))
    }
}
