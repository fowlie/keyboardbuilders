package net.keyboardbuilders.keyboardbuilders.web

import org.junit.jupiter.api.Test
import java.time.Duration
import java.time.Instant
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class HumanPassTest {

    private val now = Instant.parse("2026-12-05T20:00:00Z")
    private val passes = HumanPass("secret")

    @Test
    fun `a pass it issued is valid`() {
        assertTrue(passes.isValid(passes.issue(now), now))
    }

    @Test
    fun `a pass is valid for a year and not after`() {
        val pass = passes.issue(now)
        assertTrue(passes.isValid(pass, now.plus(Duration.ofDays(364))))
        assertFalse(passes.isValid(pass, now.plus(Duration.ofDays(366))))
    }

    @Test
    fun `a pass with a changed expiry is refused`() {
        val pass = passes.issue(now)
        val later = (now.epochSecond + 10 * 365 * 86400L).toString() + "." + pass.substringAfter(".")
        assertFalse(passes.isValid(later, now))
    }

    @Test
    fun `a pass signed with another secret is refused`() {
        assertFalse(passes.isValid(HumanPass("other").issue(now), now))
    }

    @Test
    fun `the old unsigned cookie and garbage are refused`() {
        for (value in listOf("1", "", ".", "abc.def", "123.", "x".repeat(500))) {
            assertFalse(passes.isValid(value, now), value)
        }
    }
}
