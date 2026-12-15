package com.zenoai.screens

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.zenoai.data.ConversationDto
import com.zenoai.data.MessageDto
import com.zenoai.network.ApiClient
import com.zenoai.voice.VoiceHelper
import kotlinx.coroutines.launch

@Composable
fun AssistantScreen(api: ApiClient, voice: VoiceHelper) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()

    var activeConvId by remember { mutableStateOf<String?>(null) }
    var messages by remember { mutableStateOf<List<MessageDto>>(emptyList()) }
    var prompt by remember { mutableStateOf("") }
    var language by remember { mutableStateOf("en") }
    var sending by remember { mutableStateOf(false) }
    var listening by remember { mutableStateOf(false) }
    var infoMsg by remember { mutableStateOf<String?>(null) }

    val micPermLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            listening = true
            voice.startListening(
                languageCode = language,
                onResult = { txt -> prompt = txt; listening = false },
                onError = { err -> infoMsg = err; listening = false }
            )
        } else {
            infoMsg = "Microphone permission is required for voice input."
        }
    }

    LaunchedEffect(Unit) {
        try {
            val convs = api.get<List<ConversationDto>>("/conversations")
            if (convs.isNotEmpty()) {
                activeConvId = convs.first().id
                messages = api.get<List<MessageDto>>("/conversations/${activeConvId}/messages")
            }
        } catch (_: Exception) {
        }
    }

    fun sendPrompt() {
        val text = prompt.trim()
        if (text.isEmpty() || sending) return
        scope.launch {
            sending = true
            infoMsg = null
            try {
                val cid = activeConvId ?: api.post<ConversationDto>(
                    "/conversations",
                    mapOf("title" to text.take(50), "mode" to "assistant")
                ).also { activeConvId = it.id }.id

                prompt = ""
                api.post<Map<String, Any>>(
                    "/conversations/$cid/messages",
                    mapOf("content" to text, "language" to language)
                )
                messages = api.get("/conversations/$cid/messages")
            } catch (ex: Exception) {
                infoMsg = ex.message
            } finally {
                sending = false
            }
        }
    }

    Column(modifier = Modifier.fillMaxSize().padding(12.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            listOf("en" to "English", "ta" to "தமிழ்", "ta-en" to "Bilingual").forEach { (code, lbl) ->
                FilterChip(
                    selected = language == code,
                    onClick = { language = code },
                    label = { Text(lbl) }
                )
            }
            Spacer(Modifier.weight(1f))
            TextButton(onClick = {
                scope.launch {
                    val created = api.post<ConversationDto>(
                        "/conversations",
                        mapOf("title" to "New Conversation", "mode" to "assistant")
                    )
                    activeConvId = created.id
                    messages = emptyList()
                }
            }) {
                Text("New Chat")
            }
        }

        infoMsg?.let {
            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }

        LazyColumn(
            modifier = Modifier.weight(1f).fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            items(messages) { msg ->
                val isUser = msg.role == "user"
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = if (isUser) Arrangement.End else Arrangement.Start
                ) {
                    Card(
                        shape = RoundedCornerShape(14.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (isUser) MaterialTheme.colorScheme.primary
                            else MaterialTheme.colorScheme.surfaceVariant
                        ),
                        modifier = Modifier.widthIn(max = 310.dp)
                    ) {
                        Column(modifier = Modifier.padding(12.dp)) {
                            Text(
                                text = msg.content,
                                color = if (isUser) MaterialTheme.colorScheme.onPrimary
                                else MaterialTheme.colorScheme.onSurface
                            )
                            if (!isUser) {
                                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                                    IconButton(onClick = { voice.speak(msg.content, language) }) {
                                        Icon(Icons.Default.VolumeUp, contentDescription = "Speak")
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        if (sending) {
            LinearProgressIndicator(modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp))
        }

        Row(
            modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            IconButton(onClick = {
                voice.stopSpeaking()
                if (ContextCompat.checkSelfPermission(ctx, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                    listening = true
                    voice.startListening(
                        languageCode = language,
                        onResult = { txt -> prompt = txt; listening = false },
                        onError = { err -> infoMsg = err; listening = false }
                    )
                } else {
                    micPermLauncher.launch(Manifest.permission.RECORD_AUDIO)
                }
            }) {
                Icon(
                    Icons.Default.Mic,
                    contentDescription = "Voice Input",
                    tint = if (listening) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary
                )
            }

            OutlinedTextField(
                value = prompt,
                onValueChange = { prompt = it },
                placeholder = { Text("Ask ZENO...") },
                modifier = Modifier.weight(1f),
                maxLines = 3
            )

            IconButton(onClick = { sendPrompt() }, enabled = !sending) {
                Icon(Icons.AutoMirrored.Filled.Send, contentDescription = "Send")
            }
        }
    }
}
