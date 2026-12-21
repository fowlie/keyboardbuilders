package net.keyboardbuilders.keyboardbuilders.moderation

import org.springframework.jdbc.core.simple.JdbcClient
import org.springframework.stereotype.Component
import java.time.Instant

private val GITHUB_REPO = Regex(
    """^(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)/([A-Za-z0-9._-]+?)(?:\.git)?(?:[/?#].*)?$""",
)

/** GitHub's own top-level pages, which look like `owner/name` and are not repos. */
private val NOT_OWNERS = setOf("orgs", "settings", "topics", "search", "marketplace", "sponsors", "features")

/** `owner/name` from any address inside a GitHub repo, or null. */
fun githubRepo(input: String): String? {
    val m = GITHUB_REPO.matchEntire(input.trim()) ?: return null
    val (owner, name) = m.destructured
    if (owner.lowercase() in NOT_OWNERS || name == "." || name == "..") return null
    return "$owner/$name"
}

/** Repos people asked the site to add. The app writes them; the intake bot reads them. */
@Component
class Submissions(private val db: JdbcClient) {

    fun has(repo: String): Boolean =
        db.sql("SELECT 1 FROM submission WHERE repo = ?").param(repo.lowercase())
            .query(Int::class.java).optional().isPresent

    fun countBy(login: String, since: Instant): Int =
        db.sql("SELECT COUNT(*) FROM submission WHERE by_login = ? AND at >= ?")
            .params(login, since.toString()).query(Int::class.java).single()

    fun record(repo: String, by: String) {
        db.sql("INSERT INTO submission (repo, by_login) VALUES (?, ?) ON CONFLICT (repo) DO NOTHING")
            .params(repo.lowercase(), by).update()
    }
}
