package net.keyboardbuilders.keyboardbuilders.web

import org.altcha.altcha.v2.Altcha
import org.junit.jupiter.api.Test
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.test.web.server.LocalServerPort
import tools.jackson.databind.json.JsonMapper
import java.net.URI
import java.net.URLEncoder
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Instant
import java.util.Base64
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** Over real HTTP: MockMvc does not carry out the forward to the check page. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = [
    "keyboardbuilders.human-check.enabled=true",
    "keyboardbuilders.human-check.secret=test-secret",
    "keyboardbuilders.human-check.cost=1",
])
class HumanCheckTest {

    @LocalServerPort var port = 0

    private val http = HttpClient.newHttpClient()
    private val json = JsonMapper.builder().build()
    private val pass = "kb_human=" + HumanPass("test-secret").issue(Instant.now())

    private fun get(path: String, cookie: String? = null): HttpResponse<String> {
        val request = HttpRequest.newBuilder(URI("http://localhost:$port$path"))
        if (cookie != null) request.header("Cookie", cookie)
        return http.send(request.build(), HttpResponse.BodyHandlers.ofString())
    }

    private fun post(altcha: String, back: String): HttpResponse<String> {
        val form = "altcha=" + URLEncoder.encode(altcha, Charsets.UTF_8) + "&back=" + URLEncoder.encode(back, Charsets.UTF_8)
        val request = HttpRequest.newBuilder(URI("http://localhost:$port/human"))
            .header("Content-Type", "application/x-www-form-urlencoded")
            .POST(HttpRequest.BodyPublishers.ofString(form))
        return http.send(request.build(), HttpResponse.BodyHandlers.ofString())
    }

    private fun HttpResponse<String>.header(name: String) = headers().firstValue(name).orElse(null)

    private fun HttpResponse<String>.passCookie() =
        headers().allValues("Set-Cookie").firstOrNull { it.startsWith("kb_human=") }

    private fun isCheckPage(html: String) = "<altcha-widget" in html

    @Test
    fun `a filtered list without a pass shows the check instead`() {
        val response = get("/designs?body=split")

        assertEquals(200, response.statusCode())
        assertTrue(isCheckPage(response.body()))
        assertTrue("noindex" in response.body())
        assertEquals("no-store", response.header("Cache-Control"))
    }

    @Test
    fun `a filtered list with a pass is the list`() {
        val html = get("/designs?body=split", pass).body()

        assertFalse(isCheckPage(html))
        assertTrue("result-card" in html)
    }

    @Test
    fun `the old unsigned cookie is no pass`() {
        val html = get("/designs?body=split", "kb_human=1").body()

        assertTrue(isCheckPage(html))
    }

    @Test
    fun `compare and the family tree without a pass show the check`() {
        for (path in listOf("/designs/compare?a=klor&b=plain60-c", "/designs/compare?a=klor", "/designs/graph", "/designs/graph.json")) {
            assertTrue(isCheckPage(get(path).body()), path)
        }
    }

    @Test
    fun `compare and the family tree with a pass are the pages`() {
        assertTrue("compare-view" in get("/designs/compare?a=klor&b=plain60-c", pass).body())
        assertTrue("data-src=\"/designs/graph.json\"" in get("/designs/graph", pass).body())
        assertTrue(get("/designs/graph.json", pass).body().startsWith("{"))
    }

    @Test
    fun `the check page sends you back to the compare you asked for`() {
        val html = get("/designs/compare?a=klor&b=plain60-c").body()

        assertTrue("""value="/designs/compare?a=klor&amp;b=plain60-c"""" in html, html)
    }

    @Test
    fun `a solved challenge goes back to a compare or the family tree`() {
        for (back in listOf("/designs/compare?a=klor&b=plain60-c#swap", "/designs/graph?family=lily58")) {
            assertEquals(back, post(solvedPayload(), back).header("Location"), back)
        }
    }

    @Test
    fun `the full list and its pages need no pass`() {
        for (path in listOf("/designs", "/designs?page=2", "/")) {
            assertFalse(isCheckPage(get(path).body()), path)
        }
    }

    @Test
    fun `a solved challenge earns a pass and goes back to the list`() {
        val response = post(solvedPayload(), "/designs?body=split")

        assertEquals(303, response.statusCode())
        assertEquals("/designs?body=split", response.header("Location"))
        val cookie = assertNotNull(response.passCookie())
        assertTrue(HumanPass("test-secret").isValid(cookie.substringAfter("=").substringBefore(";"), Instant.now()))
        assertTrue("Secure" in cookie && "HttpOnly" in cookie)
    }

    @Test
    fun `a wrong solution earns nothing`() {
        val solved = String(Base64.getDecoder().decode(solvedPayload()))
        val wrong = Base64.getEncoder().encodeToString(
            solved.replace(Regex(""""derivedKey":"[0-9a-f]+""""), """"derivedKey":"00"""").toByteArray()
        )
        val response = post(wrong, "/designs?body=split")

        assertNull(response.passCookie())
        assertEquals("/designs?body=split", response.header("Location"))
    }

    @Test
    fun `back goes only to a filtered list on this site`() {
        for (back in listOf("https://example.com/", "//example.com/designs?x=1", "/about", "")) {
            assertEquals("/designs", post(solvedPayload(), back).header("Location"), back)
        }
    }

    private fun solvedPayload(): String {
        val challengeJson = get("/human/challenge").body()
        val stub = """{"challenge":$challengeJson,"solution":{"counter":0,"derivedKey":"00"}}"""
        val challenge = Altcha.parsePayload(Base64.getEncoder().encodeToString(stub.toByteArray())).challenge()
        val solution = Altcha.solveChallenge(challenge, Altcha.kdf(challenge.parameters().algorithm()))
        val payload = mapOf(
            "challenge" to json.readTree(challengeJson),
            "solution" to mapOf("counter" to solution.counter(), "derivedKey" to solution.derivedKey()),
        )
        return Base64.getEncoder().encodeToString(json.writeValueAsBytes(payload))
    }
}
