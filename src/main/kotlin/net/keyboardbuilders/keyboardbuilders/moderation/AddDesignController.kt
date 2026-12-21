package net.keyboardbuilders.keyboardbuilders.moderation

import jakarta.servlet.http.HttpServletResponse
import net.keyboardbuilders.keyboardbuilders.catalog.DesignCatalog
import net.keyboardbuilders.keyboardbuilders.web.Head
import net.keyboardbuilders.keyboardbuilders.web.SiteUrl
import org.springframework.http.HttpStatus
import org.springframework.security.core.annotation.AuthenticationPrincipal
import org.springframework.security.oauth2.core.user.OAuth2User
import org.springframework.security.web.csrf.CsrfToken
import org.springframework.stereotype.Controller
import org.springframework.ui.Model
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestParam
import org.springframework.web.server.ResponseStatusException
import java.net.URLEncoder
import java.time.Duration
import java.time.Instant

/** Enough for anyone adding by hand, and a ceiling on what a script could queue. */
private const val PER_DAY = 20

/**
 * Add a design by its GitHub address (owner, 2026-12-21). Anyone signed in; the intake bot
 * reads the repo within ten minutes and puts a yes/no to a moderator at /moderation.
 */
@Controller
class AddDesignController(
    private val submissions: Submissions,
    private val catalog: DesignCatalog,
    private val site: SiteUrl,
) {

    @GetMapping("/designs/add")
    fun form(
        @RequestParam(required = false) sent: String?,
        @RequestParam(required = false) waiting: String?,
        @RequestParam(name = "on-site", required = false) onSite: String?,
        csrf: CsrfToken,
        model: Model,
    ): String = page(model, csrf, sent = sent, waiting = waiting,
        onSite = onSite?.let { catalog.bySlug(it) }?.let { it.core.slug.value to it.core.name.value })

    @PostMapping("/designs/add")
    fun add(
        @AuthenticationPrincipal user: OAuth2User,
        @RequestParam url: String,
        csrf: CsrfToken,
        model: Model,
        response: HttpServletResponse,
    ): String {
        val login = user.getAttribute<String>("login")!!
        val repo = githubRepo(url)?.lowercase()
        if (repo == null) {
            response.status = HttpStatus.BAD_REQUEST.value()
            return page(model, csrf, typed = url,
                error = "That isn't a GitHub repo address. It should look like https://github.com/owner/name.")
        }
        onSite(repo)?.let { return "redirect:/designs/add?on-site=$it" }
        if (submissions.has(repo)) return "redirect:/designs/add?waiting=${enc(repo)}"
        if (submissions.countBy(login, Instant.now().minus(Duration.ofDays(1)).truncatedTo(java.time.temporal.ChronoUnit.SECONDS)) >= PER_DAY) {
            throw ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS, "$PER_DAY a day is the limit. Try again tomorrow.")
        }
        submissions.record(repo, login)
        return "redirect:/designs/add?sent=${enc(repo)}"
    }

    /** The slug of a design whose sources name this repo. */
    private fun onSite(repo: String): String? = catalog.all().firstOrNull { d ->
        d.core.sources.any { githubRepo(it.url)?.lowercase() == repo }
    }?.core?.slug?.value

    private fun enc(s: String) = URLEncoder.encode(s, Charsets.UTF_8).replace("%2F", "/")

    private fun page(
        model: Model, csrf: CsrfToken, sent: String? = null, waiting: String? = null,
        onSite: Pair<String, String>? = null, typed: String? = null, error: String? = null,
    ): String {
        model.addAttribute("head", Head(title = "Add a design", indexable = false))
        model.addAttribute("site", site)
        model.addAttribute("csrf", csrf)
        model.addAttribute("sent", sent?.let { githubRepo("github.com/$it") })
        model.addAttribute("waiting", waiting?.let { githubRepo("github.com/$it") })
        model.addAttribute("onSiteSlug", onSite?.first)
        model.addAttribute("onSiteName", onSite?.second)
        model.addAttribute("typed", typed ?: "")
        model.addAttribute("error", error)
        return "addDesign"
    }
}
