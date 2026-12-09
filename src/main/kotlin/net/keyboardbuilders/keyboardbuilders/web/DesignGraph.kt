package net.keyboardbuilders.keyboardbuilders.web

import net.keyboardbuilders.keyboardbuilders.catalog.DesignCatalog
import net.keyboardbuilders.keyboardbuilders.catalog.FamilyCatalog
import net.keyboardbuilders.keyboardbuilders.domain.Ancestor
import net.keyboardbuilders.keyboardbuilders.domain.FamilyName
import net.keyboardbuilders.keyboardbuilders.domain.knownOrNull
import org.springframework.stereotype.Component
import org.springframework.stereotype.Controller
import org.springframework.ui.Model
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.http.CacheControl
import org.springframework.http.ResponseEntity
import java.time.Duration
import java.time.Instant

/**
 * `/designs/graph`: every design and how the catalog says they relate -- one PCB of a
 * family, or crediting another design, a whole family, or a keyboard we do not hold.
 * Only recorded relations: facet likeness is "boards like this", not an edge here.
 */
@Component
class DesignGraph(
    private val catalog: DesignCatalog,
    private val families: FamilyCatalog,
    private val photos: Photos,
    private val silhouettes: Silhouettes,
) {
    @Volatile private var cached: Pair<Instant, Graph>? = null

    /** [build], kept five minutes: an unpublished design leaves the graph within that. */
    fun current(): Graph {
        val now = Instant.now()
        cached?.let { (at, graph) -> if (Duration.between(at, now) < TTL) return graph }
        return build().also { cached = now to it }
    }

    /** Where a design page links into the graph: only a design with a line to draw. */
    fun hrefFor(slug: String): String? =
        "d:$slug".takeIf { id -> current().links.any { it.source == id || it.target == id } }
            ?.let { "/designs/graph?design=$slug" }

    fun build(): Graph {
        val designs = catalog.all()
        val nodes = mutableListOf<GraphNode>()
        val links = mutableListOf<GraphLink>()

        for (design in designs) {
            val slug = design.core.slug.value
            val row = design.toRow(silhouettes)
            val photo = photos.of(slug)?.let(Photos::cardUrl)
            nodes += GraphNode(
                id = "d:$slug",
                kind = "design",
                name = row.name,
                href = "/designs/$slug",
                by = design.core.sources.credit()?.handle,
                chips = row.shape,
                summary = design.extras.summary.knownOrNull(),
                photo = photo,
                drawing = if (photo == null && silhouettes.isDrawn(slug)) row.silhouette else null,
            )
        }

        val familyIds = mutableMapOf<FamilyName, String>()
        for (family in families.all()) {
            val members = familyMembers(family.name, catalog)
            if (members.size < 2) continue
            val id = "f:${family.slug}"
            familyIds[family.name] = id
            nodes += GraphNode(
                id = id, kind = "family", name = family.name.value, href = familyHref(family.name),
                chips = listOf("${members.size} designs"),
            )
            for (member in members) links += GraphLink("d:${member.core.slug.value}", id, "family")
        }

        val held = designs.map { it.core.slug.value }.toSet()
        val external = mutableMapOf<String, GraphNode>()
        for (design in designs) {
            val from = "d:${design.core.slug.value}"
            for (ancestor in design.extras.basedOn.knownOrNull().orEmpty()) {
                val to = when (ancestor) {
                    is Ancestor.Held -> ancestor.slug.value.takeIf { it in held }?.let { "d:$it" }
                    is Ancestor.Family -> familyIds[ancestor.name]
                    is Ancestor.External -> external.getOrPut(ancestor.url) {
                        GraphNode(id = "x:${ancestor.url}", kind = "external", name = ancestor.name, href = ancestor.url)
                    }.id
                } ?: continue
                links += GraphLink(from, to, "based_on")
            }
        }
        nodes += external.values
        return Graph(nodes, links)
    }

    private companion object {
        val TTL: Duration = Duration.ofMinutes(5)
    }
}

data class Graph(val nodes: List<GraphNode>, val links: List<GraphLink>)

data class GraphNode(
    val id: String,
    /** design, family or external. */
    val kind: String,
    val name: String,
    val href: String?,
    val by: String? = null,
    val chips: List<String> = emptyList(),
    val summary: String? = null,
    val photo: String? = null,
    /** Inline SVG of the drawn layout, only where there is no [photo]. */
    val drawing: String? = null,
)

/** [kind] is family (a member to its family) or based_on (a design to what it credits). */
data class GraphLink(val source: String, val target: String, val kind: String)

@Controller
class GraphController(private val graph: DesignGraph, private val site: SiteUrl) {

    @GetMapping("/designs/graph")
    fun page(model: Model): String {
        model.addAttribute("head", Head(
            title = "Family tree",
            description = "Which keyboard was based on which, drawn as a map of every design on the site.",
            canonical = site.of("/designs/graph"),
            image = site.of("/og.png"),
        ))
        return "designs/graph"
    }

    /** Five minutes in the browser too, as long as the server keeps it. */
    @GetMapping("/designs/graph.json", produces = ["application/json"])
    fun data(): ResponseEntity<Graph> =
        ResponseEntity.ok().cacheControl(CacheControl.maxAge(Duration.ofMinutes(5)).cachePublic()).body(graph.current())
}
