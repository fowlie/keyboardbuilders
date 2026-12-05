package net.keyboardbuilders.keyboardbuilders.web

import java.security.MessageDigest
import java.time.Duration
import java.time.Instant
import java.util.Base64
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/** The `kb_human` cookie: an expiry and its signature, so only a solved check can make one. */
class HumanPass(private val secret: String) {

    fun issue(now: Instant): String {
        val expires = now.plus(LIFETIME).epochSecond.toString()
        return "$expires.${sign(expires)}"
    }

    fun isValid(value: String, now: Instant): Boolean {
        val expires = value.substringBefore(".", "")
        val signature = value.substringAfter(".", "")
        val seconds = expires.toLongOrNull() ?: return false
        if (seconds < now.epochSecond) return false
        return MessageDigest.isEqual(sign(expires).toByteArray(), signature.toByteArray())
    }

    private fun sign(expires: String): String {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(secret.toByteArray(), "HmacSHA256"))
        return Base64.getUrlEncoder().withoutPadding().encodeToString(mac.doFinal("kb_human:$expires".toByteArray()))
    }

    companion object {
        val LIFETIME: Duration = Duration.ofDays(365)
    }
}
