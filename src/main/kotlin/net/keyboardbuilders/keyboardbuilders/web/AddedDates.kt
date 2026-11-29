package net.keyboardbuilders.keyboardbuilders.web

import org.springframework.beans.factory.annotation.Value
import org.springframework.core.io.Resource
import org.springframework.stereotype.Component
import tools.jackson.databind.ObjectMapper
import tools.jackson.module.kotlin.readValue
import java.time.LocalDate

/**
 * The day each design was added to the site, from `scripts/added_dates.py`: the earliest
 * day its slug, an old slug it was renamed from, or one of its board files was published.
 * A design missing here (none should be) has no date rather than today's.
 */
@Component
class AddedDates(
    mapper: ObjectMapper,
    @Value("classpath:seed/added.json") resource: Resource,
) {
    private val dates: Map<String, LocalDate> =
        resource.inputStream.use { mapper.readValue<Map<String, String>>(it) }
            .mapValues { LocalDate.parse(it.value) }

    fun of(slug: String): LocalDate? = dates[slug]
}
