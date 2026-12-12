package com.otpbot.mimic.recording

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Salva, lista, carrega e exclui gravações em JSON no armazenamento do app. */
class RecordingRepository(context: Context) {
    private val directory = File(context.filesDir, "recordings")

    fun list(): List<RecordingSummary> {
        directory.mkdirs()
        val files = directory.listFiles() ?: return emptyList()
        return files
            .filter { it.isFile && it.extension.equals("json", ignoreCase = true) }
            .mapNotNull { file -> runCatching { summaryOf(file) }.getOrNull() }
            .sortedByDescending { it.updatedAt }
    }

    fun save(recording: Recording): RecordingSummary {
        directory.mkdirs()
        val stamp = SimpleDateFormat("yyyyMMdd_HHmmss", Locale.US).format(Date())
        val slug = recording.name
            .lowercase(Locale.ROOT)
            .replace(Regex("[^a-z0-9]+"), "_")
            .trim('_')
            .ifBlank { "gravacao" }
        val file = run {
            var candidate = File(directory, "${stamp}_$slug.json")
            var suffix = 2
            while (candidate.exists()) {
                candidate = File(directory, "${stamp}_${suffix}_$slug.json")
                suffix += 1
            }
            candidate
        }
        file.writeText(toJson(recording).toString(2))
        return summaryOf(file)
    }

    fun load(fileName: String): Recording? {
        val file = safeFile(fileName)
        if (!file.isFile) return null
        return runCatching { fromJson(file) }.getOrNull()
    }

    fun delete(fileName: String): Boolean = safeFile(fileName).delete()

    private fun safeFile(fileName: String): File = File(directory, File(fileName).name)

    private fun summaryOf(file: File): RecordingSummary {
        val root = JSONObject(file.readText())
        return RecordingSummary(
            name = root.optString("name").ifBlank { file.nameWithoutExtension },
            fileName = file.name,
            eventCount = root.optJSONArray("events")?.length() ?: 0,
            updatedAt = file.lastModified(),
        )
    }

    private fun toJson(recording: Recording): JSONObject = JSONObject().apply {
        put("name", recording.name)
        put(
            "screen",
            JSONObject()
                .put("width", recording.screen.width)
                .put("height", recording.screen.height),
        )
        put(
            "events",
            JSONArray().apply {
                recording.events.forEach { add(eventToJson(it)) }
            },
        )
    }

    private fun eventToJson(event: RecordedEvent): JSONObject = JSONObject().apply {
        put("type", event.type)
        put("pointer", event.pointer)
        put("x", event.x.toDouble())
        put("y", event.y.toDouble())
        put("time", event.time)
    }

    private fun fromJson(file: File): Recording {
        val root = JSONObject(file.readText())
        val screenJson = root.optJSONObject("screen")
        val eventsJson = root.optJSONArray("events") ?: JSONArray()
        val events = buildList {
            for (index in 0 until eventsJson.length()) {
                val item = eventsJson.optJSONObject(index) ?: continue
                val pointer = item.optInt("pointer")
                val x = item.optDouble("x").toFloat()
                val y = item.optDouble("y").toFloat()
                val time = item.optLong("time")
                when (item.optString("type")) {
                    "touch_down" -> add(RecordedEvent.TouchDown(pointer, x, y, time))
                    "move" -> add(RecordedEvent.Move(pointer, x, y, time))
                    "touch_up" -> add(RecordedEvent.TouchUp(pointer, x, y, time))
                }
            }
        }
        return Recording(
            name = root.optString("name").ifBlank { file.nameWithoutExtension },
            screen = ScreenSize(
                width = screenJson?.optInt("width") ?: 0,
                height = screenJson?.optInt("height") ?: 0,
            ),
            events = events,
        )
    }
}
