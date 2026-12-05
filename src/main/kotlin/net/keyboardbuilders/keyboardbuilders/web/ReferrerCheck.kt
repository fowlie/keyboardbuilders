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
    @Volatile private var lastSweep = 0L

    /** Records the visitor, and answers whether its referrer is believable. */
    fun referrerPlausible(address: String, referer: String?): Boolean {
        val now = System.currentTimeMillis()
        val seen = lastSeen.put(visitor(address), now)?.let { now - it < windowMillis } ?: false
        if (lastSeen.size > MAX_VISITORS) sweep(now)
        return seen || !fromOwnSite(referer)
    }

    /**
     * AT MOST ONCE A MINUTE, AND A HARD CAP AFTER IT (2026-12-05). The first version swept
     * on every request once the map passed the cap. Under the residential-proxy scraper
     * (tens of thousands of fresh IPs an hour, all inside the 6-hour window) the sweep
     * freed nothing, so every request walked the whole map while it kept growing, and the
     * site went down six times in a day. A map still over the cap is cleared: the cost is
     * that real visitors' next views are judged as unseen, which only drops them from
     * analytics. The page is served the same either way.
     */
    private fun sweep(now: Long) {
        if (now - lastSweep < SWEEP_EVERY_MILLIS) return
        synchronized(this) {
            if (now - lastSweep < SWEEP_EVERY_MILLIS) return
            lastSweep = now
            lastSeen.entries.removeIf { now - it.value >= windowMillis }
            if (lastSeen.size > MAX_VISITORS) lastSeen.clear()
        }
    }

    /** For tests. */
    val size: Int get() = lastSeen.size

    private fun fromOwnSite(referer: String?): Boolean =
        referer != null && runCatching { URI(referer).host }.getOrNull().equals(ownHost, ignoreCase = true)

    /** IPv6 by its /64, since phones and homes rotate within it. */
    private fun visitor(address: String): String =
        if (':' in address) address.split(':').take(4).joinToString(":") else address

    fun reset() {
        lastSeen.clear()
        lastSweep = 0L
    }

    companion object {
        const val MAX_VISITORS = 50_000
        private const val SWEEP_EVERY_MILLIS = 60_000L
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
