package com.zenoai.screens

import android.Manifest
import android.content.pm.PackageManager
import android.media.MediaRecorder
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.zenoai.data.RecordingDetailDto
import com.zenoai.data.RecordingDto
import com.zenoai.network.ApiClient
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.io.File

@Composable
fun ListenExplainScreen(api: ApiClient) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()

    var recordings by remember { mutableStateOf<List<RecordingDto>>(emptyList()) }
    var selectedDetail by remember { mutableStateOf<RecordingDetailDto?>(null) }
    var showRecorder by remember { mutableStateOf(false) }

    var title by remember { mutableStateOf("") }
    var category by remember { mutableStateOf("lecture") }
    var languageMode by remember { mutableStateOf("ta-en") }
    var consentConfirmed by remember { mutableStateOf(false) }
    var manualNotes by remember { mutableStateOf("") }

    var isRecording by remember { mutableStateOf(false) }
    var elapsedSec by remember { mutableIntStateOf(0) }
    var recorder by remember { mutableStateOf<MediaRecorder?>(null) }
    var outputFile by remember { mutableStateOf<File?>(null) }
    var statusMsg by remember { mutableStateOf<String?>(null) }
    var explainMode by remember { mutableStateOf("simple_english") }
    var askQ by remember { mutableStateOf("") }
    var askA by remember { mutableStateOf<String?>(null) }

    val audioPermLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (!granted) statusMsg = "Microphone permission is required for recording."
    }

    LaunchedEffect(Unit) {
        try {
            recordings = api.get("/listen/recordings")
        } catch (_: Exception) {
        }
    }

    LaunchedEffect(isRecording) {
        while (isRecording) {
            delay(1000)
            elapsedSec++
        }
    }

    fun startMicRecording() {
        if (!consentConfirmed) {
            statusMsg = "Please confirm participant consent before recording."
            return
        }
        if (ContextCompat.checkSelfPermission(ctx, Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            audioPermLauncher.launch(Manifest.permission.RECORD_AUDIO)
            return
        }
        val file = File(ctx.cacheDir, "zeno_rec_${System.currentTimeMillis()}.m4a")
        @Suppress("DEPRECATION")
        val mr = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) MediaRecorder(ctx) else MediaRecorder()
        mr.setAudioSource(MediaRecorder.AudioSource.MIC)
        mr.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
        mr.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
        mr.setOutputFile(file.absolutePath)
        mr.prepare()
        mr.start()
        recorder = mr
        outputFile = file
        elapsedSec = 0
        isRecording = true
        statusMsg = "Recording active..."
    }

    fun stopMicRecording() {
        try {
            recorder?.stop()
            recorder?.release()
        } catch (_: Exception) {
        }
        recorder = null
        isRecording = false
        statusMsg = "Recording stopped (${elapsedSec}s). Ready to upload & analyze."
    }

    Column(modifier = Modifier.fillMaxSize().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Text("Listen & Explain", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
            Button(onClick = { showRecorder = !showRecorder; selectedDetail = null }) {
                Text(if (showRecorder) "My Recordings" else "+ Record")
            }
        }

        statusMsg?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary) }

        if (showRecorder) {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(
                        "Privacy Notice: Always get participant permission before recording.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.error
                    )
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = consentConfirmed, onCheckedChange = { consentConfirmed = it })
                        Text("Participant consent confirmed", style = MaterialTheme.typography.bodySmall)
                    }
                    OutlinedTextField(
                        value = title,
                        onValueChange = { title = it },
                        label = { Text("Recording Title") },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        listOf("en" to "EN", "ta" to "தமிழ்", "ta-en" to "TA+EN").forEach { (code, lbl) ->
                            FilterChip(selected = languageMode == code, onClick = { languageMode = code }, label = { Text(lbl) })
                        }
                    }

                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Button(
                            onClick = { if (isRecording) stopMicRecording() else startMicRecording() },
                            colors = ButtonDefaults.buttonColors(
                                containerColor = if (isRecording) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary
                            )
                        ) {
                            Icon(if (isRecording) Icons.Default.Stop else Icons.Default.Mic, contentDescription = null)
                            Spacer(Modifier.width(6.dp))
                            Text(if (isRecording) "Stop (${elapsedSec}s)" else "Start Mic")
                        }
                    }

                    OutlinedTextField(
                        value = manualNotes,
                        onValueChange = { manualNotes = it },
                        label = { Text("Live / Spoken Transcript Text (Optional)") },
                        modifier = Modifier.fillMaxWidth(),
                        minLines = 3
                    )

                    Button(
                        onClick = {
                            scope.launch {
                                try {
                                    val recTitle = title.ifBlank { "Mobile Lecture Recording" }
                                    val created = if (outputFile != null && outputFile!!.exists()) {
                                        val fields = mutableMapOf(
                                            "title" to recTitle,
                                            "category" to category,
                                            "source_type" to "live_mic",
                                            "language_mode" to languageMode,
                                            "consent_confirmed" to consentConfirmed.toString(),
                                            "duration_seconds" to elapsedSec.toString()
                                        )
                                        if (manualNotes.isNotBlank()) fields["live_transcript"] = manualNotes
                                        api.uploadFile<RecordingDto>("/listen/recordings", "file", outputFile!!, "audio/mp4", fields)
                                    } else {
                                        api.post<RecordingDto>(
                                            "/listen/recordings/live",
                                            mapOf(
                                                "title" to recTitle,
                                                "category" to category,
                                                "language_mode" to languageMode,
                                                "duration_seconds" to elapsedSec,
                                                "consent_confirmed" to consentConfirmed,
                                                "transcript_text" to manualNotes
                                            )
                                        )
                                    }
                                    recordings = api.get("/listen/recordings")
                                    selectedDetail = api.get("/listen/recordings/${created.id}")
                                    showRecorder = false
                                } catch (ex: Exception) {
                                    statusMsg = ex.message
                                }
                            }
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text("Save & Analyze")
                    }
                }
            }
        } else if (selectedDetail != null) {
            val detail = selectedDetail!!
            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                item {
                    TextButton(onClick = { selectedDetail = null }) { Text("< Back to Recordings") }
                    Text(detail.recording.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                }
                detail.summary?.let { sum ->
                    item {
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text("Overview", fontWeight = FontWeight.SemiBold, color = MaterialTheme.colorScheme.primary)
                                Text(sum.overview, style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                    item {
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text("Simple Explanation Mode", fontWeight = FontWeight.SemiBold)
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                listOf("simple_english" to "Simple EN", "tamil" to "தமிழ்", "bilingual" to "Bilingual").forEach { (k, lbl) ->
                                    FilterChip(selected = explainMode == k, onClick = { explainMode = k }, label = { Text(lbl) })
                                }
                            }
                            Card(modifier = Modifier.fillMaxWidth()) {
                                Text(
                                    sum.simpleExplanations[explainMode] ?: "Not generated",
                                    modifier = Modifier.padding(12.dp),
                                    style = MaterialTheme.typography.bodySmall
                                )
                            }
                        }
                    }
                }
                item {
                    Card(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text("Ask ZENO About This Recording", fontWeight = FontWeight.SemiBold)
                            OutlinedTextField(
                                value = askQ,
                                onValueChange = { askQ = it },
                                label = { Text("Your question...") },
                                modifier = Modifier.fillMaxWidth()
                            )
                            Button(onClick = {
                                scope.launch {
                                    val res = api.post<Map<String, Any>>(
                                        "/listen/recordings/${detail.recording.id}/ask",
                                        mapOf("question" to askQ, "language" to languageMode)
                                    )
                                    askA = res["answer"]?.toString()
                                }
                            }) { Text("Ask") }
                            askA?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                        }
                    }
                }
            }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(recordings) { rec ->
                    Card(
                        onClick = {
                            scope.launch {
                                selectedDetail = api.get("/listen/recordings/${rec.id}")
                            }
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(modifier = Modifier.padding(14.dp)) {
                            Text(rec.title, fontWeight = FontWeight.SemiBold)
                            Text(
                                "${rec.category} | ${rec.languageMode} | ${rec.durationSeconds.toInt()}s | ${rec.status}",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                }
            }
        }
    }
}
