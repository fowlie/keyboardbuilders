package net.keyboardbuilders.keyboardbuilders.web

import org.springframework.web.context.request.RequestContextHolder
import org.springframework.web.context.request.ServletRequestAttributes

/**
 * `?embed=1`: the page drawn without the site's header and footer, for the design graph's
 * side panel. Read here rather than passed down because `layout.kte` has no model of its own.
 */
object Embedded {
    fun requested(): Boolean =
        (RequestContextHolder.getRequestAttributes() as? ServletRequestAttributes)
            ?.request?.getParameter("embed") != null
}
