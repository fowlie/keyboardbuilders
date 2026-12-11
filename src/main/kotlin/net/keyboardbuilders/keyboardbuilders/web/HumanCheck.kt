package net.keyboardbuilders.keyboardbuilders.web

import jakarta.servlet.FilterChain
import jakarta.servlet.http.HttpServletRequest
import jakarta.servlet.http.HttpServletResponse
import org.altcha.altcha.v2.Altcha
import org.slf4j.LoggerFactory
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty
import org.springframework.http.HttpHeaders
import org.springframework.http.HttpStatus
import org.springframework.http.MediaType
import org.springframework.http.ResponseCookie
import org.springframework.http.ResponseEntity
import org.springframework.stereotype.Component
import org.springframework.stereotype.Controller
import org.springframework.ui.Model
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.bind.annotation.ResponseBody
import org.springframework.web.filter.OncePerRequestFilter
import java.time.Instant
import java.util.Base64

/**
 * An "I'm human" checkbox (ALTCHA proof of work) in front of filtered lists, compare and
 * the family tree, the pages scrapers flood. A solved check earns a signed `kb_human` cookie for a year.
 */
@Component
@ConditionalOnProperty("keyboardbuilders.human-check.enabled", havingValue = "true")
class HumanCheck(
    @Value("\${keyboardbuilders.human-check.secret:}") configured: String,
    @Value("\${keyboardbuilders.human-check.cost:5000}") val cost: Int,
) {
    val secret: String = configured.ifBlank {
        LoggerFactory.getLogger(HumanCheck::class.java)
            .warn("No KB_HUMAN_SECRET: passes made now stop working at the next restart")
        Base64.getEncoder().encodeToString(Altcha.randomBytes(32))
    }
    val passes = HumanPass(secret)

    fun hasPass(request: HttpServletRequest): Boolean =
        request.cookies.orEmpty().any { it.name == COOKIE && passes.isValid(it.value, Instant.now()) }

    companion object {
        const val COOKIE = "kb_human"
        const val ALGORITHM = "PBKDF2/SHA-256"

        private val GATED = setOf("/designs/compare", "/designs/graph", "/designs/graph.json")

        /** A list narrowed by anything but its page number, a compare, or the family tree. */
        fun isGated(request: HttpServletRequest): Boolean =
            request.method == "GET" && (request.requestURI in GATED ||
                request.requestURI == "/designs" && request.parameterMap.keys.any { it != "page" })

        /** Only back to a gated page on this site. */
        fun safeBack(back: String?): String =
            if (back != null && (back.startsWith("/designs?") || GATED.any { back.startsWith(it) }) &&
                back.none { it == '\r' || it == '\n' }) back
            else "/designs"
    }
}

@Component
@ConditionalOnProperty("keyboardbuilders.human-check.enabled", havingValue = "true")
class HumanCheckFilter(private val check: HumanCheck) : OncePerRequestFilter() {

    override fun shouldNotFilter(request: HttpServletRequest) =
        !HumanCheck.isGated(request) || check.hasPass(request)

    override fun doFilterInternal(request: HttpServletRequest, response: HttpServletResponse, chain: FilterChain) {
        request.setAttribute(BACK, request.requestURI + (request.queryString?.let { "?$it" } ?: ""))
        request.getRequestDispatcher("/human").forward(request, response)
    }

    companion object {
        const val BACK = "humanCheckBack"
    }
}

@Controller
@ConditionalOnProperty("keyboardbuilders.human-check.enabled", havingValue = "true")
class HumanCheckController(private val check: HumanCheck, private val site: SiteUrl) {

    @GetMapping("/human")
    fun page(request: HttpServletRequest, response: HttpServletResponse, model: Model): String {
        response.setHeader(HttpHeaders.CACHE_CONTROL, "no-store")
        model.addAttribute("head", Head(title = "Just a moment", indexable = false))
        model.addAttribute("back", HumanCheck.safeBack(request.getAttribute(HumanCheckFilter.BACK) as String?))
        return "human"
    }

    @GetMapping("/human/challenge", produces = [MediaType.APPLICATION_JSON_VALUE])
    @ResponseBody
    fun challenge(response: HttpServletResponse): String {
        response.setHeader(HttpHeaders.CACHE_CONTROL, "no-store")
        return Altcha.createChallenge(
            Altcha.CreateChallengeOptions()
                .algorithm(HumanCheck.ALGORITHM)
                .cost(check.cost)
                .hmacSignatureSecret(check.secret)
                .expiresInSeconds(600)
        ).toJson()
    }

    @PostMapping("/human")
    fun solve(@RequestParam(required = false) altcha: String?, @RequestParam(required = false) back: String?): ResponseEntity<Void> {
        val target = HumanCheck.safeBack(back)
        val reply = ResponseEntity.status(HttpStatus.SEE_OTHER).header(HttpHeaders.LOCATION, target)
        if (!solved(altcha)) return reply.build()
        val cookie = ResponseCookie.from(HumanCheck.COOKIE, check.passes.issue(Instant.now()))
            .maxAge(HumanPass.LIFETIME).path("/").secure(true).httpOnly(true).sameSite("Lax").build()
        return reply.header(HttpHeaders.SET_COOKIE, cookie.toString()).build()
    }

    private fun solved(payload: String?): Boolean {
        if (payload.isNullOrBlank() || payload.length > 4096) return false
        return try {
            Altcha.verifySolution(payload, check.secret, Altcha.kdf(HumanCheck.ALGORITHM)).verified()
        } catch (_: Exception) {
            false
        }
    }
}
