package net.keyboardbuilders.keyboardbuilders.web

import jakarta.servlet.http.HttpServletRequest
import jakarta.servlet.http.HttpServletResponse
import org.springframework.beans.factory.annotation.Value
import org.springframework.context.annotation.Configuration
import org.springframework.stereotype.Component
import org.springframework.web.method.HandlerMethod
import org.springframework.web.servlet.HandlerInterceptor
import org.springframework.web.servlet.config.annotation.InterceptorRegistry
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer
import java.net.URI
import java.util.concurrent.ConcurrentHashMap

/** Addresses that loaded a page lately. A scraper claims our own pages as referrer from fresh IPs (2026-12-03). */
@Component
class KnownVisitors(
    @Value("\${keyboardbuilders.known-visitor-millis:21600000}") private val windowMillis: Long,
    site: SiteUrl,
) {
    private val lastSeen = ConcurrentHashMap<String, Long>()
    private val ownHost = URI(site.of("/")).host

    /** Records the visitor, and answers whether its referrer is believable. */
    fun referrerPlausible(address: String, referer: String?): Boolean {
        val now = System.currentTimeMillis()
        val seen = lastSeen.put(visitor(address), now)?.let { now - it < windowMillis } ?: false
        if (lastSeen.size > MAX_VISITORS) lastSeen.entries.removeIf { now - it.value >= windowMillis }
        return seen || !fromOwnSite(referer)
    }

    private fun fromOwnSite(referer: String?): Boolean =
        referer != null && runCatching { URI(referer).host }.getOrNull().equals(ownHost, ignoreCase = true)

    /** IPv6 by its /64, since phones and homes rotate within it. */
    private fun visitor(address: String): String =
        if (':' in address) address.split(':').take(4).joinToString(":") else address

    fun reset() = lastSeen.clear()

    private companion object {
        const val MAX_VISITORS = 50_000
    }
}

/** Checks each controller GET once, error dispatches included. */
@Component
class ReferrerCheckInterceptor(private val visitors: KnownVisitors) : HandlerInterceptor {
    override fun preHandle(request: HttpServletRequest, response: HttpServletResponse, handler: Any): Boolean {
        if (request.method == "GET" && handler is HandlerMethod && request.getAttribute(ATTRIBUTE) == null) {
            request.setAttribute(ATTRIBUTE, visitors.referrerPlausible(request.remoteAddr, request.getHeader("Referer")))
        }
        return true
    }

    companion object {
        const val ATTRIBUTE = "keyboardbuilders.referrerPlausible"
    }
}

@Configuration
class ReferrerCheckConfig(private val interceptor: ReferrerCheckInterceptor) : WebMvcConfigurer {
    override fun addInterceptors(registry: InterceptorRegistry) {
        registry.addInterceptor(interceptor)
    }
}
