package net.keyboardbuilders.keyboardbuilders.web

import net.keyboardbuilders.keyboardbuilders.catalog.DesignCatalog
import net.keyboardbuilders.keyboardbuilders.catalog.FamilyCatalog
import org.junit.jupiter.api.Test
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.boot.test.context.SpringBootTest
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc
import org.springframework.test.web.servlet.MockMvc
import org.springframework.test.web.servlet.get
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

/** `/designs/graph`: every design as a node, linked to its family and to what it credits. */
@SpringBootTest
@AutoConfigureMockMvc
class DesignGraphTest {

    @Autowired lateinit var mockMvc: MockMvc
    @Autowired lateinit var graph: DesignGraph
    @Autowired lateinit var designs: DesignCatalog
    @Autowired lateinit var families: FamilyCatalog

    private val built by lazy { graph.build() }
    private fun linked(source: String, target: String, kind: String) =
        built.links.any { it.source == source && it.target == target && it.kind == kind }

    @Test
    fun `every published design is a node`() {
        val ids = built.nodes.map { it.id }.toSet()
        for (design in designs.all()) assertTrue("d:${design.core.slug.value}" in ids, design.core.slug.value)
    }

    @Test
    fun `every family member links to its family's node`() {
        for (family in families.all()) {
            val node = built.nodes.single { it.id == "f:${family.slug}" }
            assertEquals("/designs/families/${family.slug}", node.href)
            for (member in familyMembers(family.name, designs)) {
                assertTrue(linked("d:${member.core.slug.value}", node.id, "family"), member.core.slug.value)
            }
        }
    }

    @Test
    fun `a credit to one design links the two designs`() {
        // adelheid's README: "It's a fork of FateNozomi's Arisu files".
        assertTrue(linked("d:adelheid", "d:arisu", "based_on"))
    }

    @Test
    fun `a credit to a whole family links the family's node`() {
        val klor = designs.all().first { it.core.slug.value.startsWith("klor") }
        assertTrue(linked("d:${klor.core.slug.value}", "f:sofle", "based_on"))
    }

    @Test
    fun `a credit outside the catalog is a node that links out`() {
        val external = built.nodes.filter { it.kind == "external" }
        assertTrue(external.isNotEmpty())
        for (node in external) {
            assertTrue(node.href!!.startsWith("http"), node.href)
            assertTrue(built.links.any { it.target == node.id }, node.id)
        }
    }

    @Test
    fun `every link joins two nodes the graph holds`() {
        val ids = built.nodes.map { it.id }.toSet()
        for (link in built.links) {
            assertTrue(link.source in ids && link.target in ids, link.toString())
        }
    }

    @Test
    fun `a design node carries what its preview card shows`() {
        val corne = built.nodes.single { it.id == "d:corne-cherry-v4" }
        assertEquals("Corne Cherry v4", corne.name)
        assertEquals("/designs/corne-cherry-v4", corne.href)
        assertEquals("foostan", corne.by)
        assertTrue(corne.chips.isNotEmpty())
        assertNotNull(corne.photo ?: corne.drawing)
    }

    /** Two fixed URLs need no human check, but a flood of graph.json must not rebuild it each time. */
    @Test
    fun `repeated requests share one built graph`() {
        assertTrue(graph.current() === graph.current())
    }

    @Test
    fun `the page and its data both answer`() {
        val page = mockMvc.get("/designs/graph").andReturn().response
        assertEquals(200, page.status)
        assertTrue("/designs/graph.json" in page.contentAsString)

        val data = mockMvc.get("/designs/graph.json").andReturn().response
        assertEquals(200, data.status)
        assertTrue(data.contentType!!.startsWith("application/json"), data.contentType)
        assertTrue(""""id":"d:adelheid"""" in data.contentAsString)
        assertEquals("max-age=300, public", data.getHeader("Cache-Control"))
    }

    @Test
    fun `a design page links to itself in the graph`() {
        val html = mockMvc.get("/designs/adelheid").andReturn().response.contentAsString
        assertTrue("""href="/designs/graph?design=adelheid"""" in html)
    }

    @Test
    fun `a family page links to the family in the graph`() {
        val html = mockMvc.get("/designs/families/sofle").andReturn().response.contentAsString
        assertTrue("""href="/designs/graph?family=sofle"""" in html)
    }

    @Test
    fun `a design page opens bare inside the graph's panel, its links leaving the panel`() {
        val response = mockMvc.get("/designs/adelheid?embed=1").andReturn().response
        assertEquals(200, response.status)
        assertEquals("SAMEORIGIN", response.getHeader("X-Frame-Options"))
        assertTrue("""<body class="embedded">""" in response.contentAsString)
        assertTrue("""<base target="_top">""" in response.contentAsString)
    }

    @Test
    fun `a family page opens bare inside the graph's panel too`() {
        val html = mockMvc.get("/designs/families/sofle?embed=1").andReturn().response.contentAsString
        assertTrue("""<body class="embedded">""" in html)
    }
}
