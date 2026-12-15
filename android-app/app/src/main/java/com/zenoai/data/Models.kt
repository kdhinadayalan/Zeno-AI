package com.zenoai.data

import com.google.gson.annotations.SerializedName

data class TokenResponse(
    @SerializedName("access_token") val accessToken: String,
    @SerializedName("refresh_token") val refreshToken: String
)

data class UserSettings(
    @SerializedName("preferred_language") val preferredLanguage: String = "en",
    val theme: String = "dark",
    @SerializedName("voice_enabled") val voiceEnabled: Boolean = true,
    @SerializedName("tts_rate") val ttsRate: Float = 1.0f,
    @SerializedName("default_explain_mode") val defaultExplainMode: String = "simple_english"
)

data class UserProfile(
    val id: String,
    val name: String,
    val email: String,
    val settings: UserSettings? = null
)

data class ConversationDto(
    val id: String,
    val title: String,
    val mode: String,
    @SerializedName("updated_at") val updatedAt: String
)

data class MessageDto(
    val id: String,
    val role: String,
    val content: String,
    @SerializedName("metadata_json") val metadata: Map<String, Any>? = null,
    @SerializedName("created_at") val createdAt: String
)

data class DocumentDto(
    val id: String,
    val filename: String,
    val status: String,
    @SerializedName("page_count") val pageCount: Int,
    @SerializedName("summary_text") val summaryText: String? = null
)

data class TaskDto(
    val id: String,
    val title: String,
    val description: String? = null,
    val status: String,
    val priority: String,
    @SerializedName("due_date") val dueDate: String? = null
)

data class RecordingDto(
    val id: String,
    val title: String,
    val category: String,
    @SerializedName("source_type") val sourceType: String,
    @SerializedName("language_mode") val languageMode: String,
    @SerializedName("duration_seconds") val durationSeconds: Double,
    val status: String
)

data class TranscriptDto(
    val id: String,
    @SerializedName("full_text") val fullText: String,
    @SerializedName("language_detected") val languageDetected: String,
    val provider: String,
    @SerializedName("word_count") val wordCount: Int
)

data class MeetingSummaryDto(
    val id: String,
    val title: String,
    @SerializedName("main_topic") val mainTopic: String,
    val overview: String,
    @SerializedName("discussion_points_json") val discussionPoints: List<String> = emptyList(),
    @SerializedName("decisions_json") val decisions: List<String> = emptyList(),
    val conclusion: String = "",
    @SerializedName("simple_explanations_json") val simpleExplanations: Map<String, String> = emptyMap()
)

data class RecordingDetailDto(
    val recording: RecordingDto,
    val transcript: TranscriptDto? = null,
    val summary: MeetingSummaryDto? = null
)

data class ApprovalDto(
    val id: String,
    @SerializedName("action_type") val actionType: String,
    val summary: String,
    val status: String
)
