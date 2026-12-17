package com.zenoai.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.zenoai.R
import com.zenoai.data.*
import com.zenoai.network.ApiClient
import com.zenoai.voice.VoiceHelper
import kotlinx.coroutines.launch

@Composable
fun HomeScreen(
    api: ApiClient,
    voice: VoiceHelper,
    user: UserProfile?,
    onNavigateTab: (Int) -> Unit
) {
    val scope = rememberCoroutineScope()
    var docCount by remember { mutableIntStateOf(0) }
    var taskCount by remember { mutableIntStateOf(0) }
    var recCount by remember { mutableIntStateOf(0) }
    var approvalCount by remember { mutableIntStateOf(0) }
    var briefingText by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        try {
            docCount = api.get<List<DocumentDto>>("/documents").size
            taskCount = api.get<List<TaskDto>>("/tasks").size
            recCount = api.get<List<RecordingDto>>("/listen/recordings").size
            approvalCount = api.get<List<ApprovalDto>>("/approvals?status=pending").size
        } catch (_: Exception) {
        }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.fillMaxWidth().padding(16.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Image(
                        painter = painterResource(id = R.drawable.zeno_avatar),
                        contentDescription = "ZENO AI Assistant",
                        contentScale = ContentScale.Crop,
                        modifier = Modifier
                            .size(132.dp)
                            .clip(CircleShape)
                            .border(2.dp, MaterialTheme.colorScheme.primary, CircleShape)
                    )
                    Spacer(Modifier.height(10.dp))
                    Text(
                        text = "Hello, ${user?.name ?: "Executive"}!",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.primary
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        text = "Think · Plan · Execute — How can I help you today?",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        textAlign = TextAlign.Center
                    )
                    Spacer(Modifier.height(12.dp))
                    Button(
                        onClick = { onNavigateTab(1) },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(Icons.Default.Mic, contentDescription = "Speak")
                        Spacer(Modifier.width(8.dp))
                        Text("Tap to Speak or Ask ZENO")
                    }
                    Spacer(Modifier.height(6.dp))
                    OutlinedButton(
                        onClick = {
                            scope.launch {
                                try {
                                    val res = api.get<Map<String, Any>>("/business/briefing")
                                    val spoken = res["spoken_text"]?.toString().orEmpty()
                                    if (spoken.isNotBlank()) {
                                        briefingText = spoken
                                        voice.speak(spoken, user?.settings?.preferredLanguage ?: "en")
                                    }
                                } catch (_: Exception) {
                                }
                            }
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(Icons.Default.VolumeUp, contentDescription = "Briefing")
                        Spacer(Modifier.width(8.dp))
                        Text("Play 60s Female CEO Briefing")
                    }
                    briefingText?.let {
                        Spacer(Modifier.height(8.dp))
                        Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }

        item {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatCard("Recordings", recCount.toString(), Modifier.weight(1f))
                StatCard("Documents", docCount.toString(), Modifier.weight(1f))
            }
        }
        item {
            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                StatCard("Tasks", taskCount.toString(), Modifier.weight(1f))
                StatCard("Approvals", approvalCount.toString(), Modifier.weight(1f))
            }
        }

        item {
            Text(
                text = "Quick Actions",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
                modifier = Modifier.padding(top = 6.dp)
            )
        }

        item {
            OutlinedButton(onClick = { onNavigateTab(2) }, modifier = Modifier.fillMaxWidth()) {
                Text("ZENO Listen & Explain (Record / Analyze)")
            }
        }
        item {
            OutlinedButton(onClick = { onNavigateTab(3) }, modifier = Modifier.fillMaxWidth()) {
                Text("Document Q&A (PDF / DOCX / PPTX)")
            }
        }
        item {
            OutlinedButton(onClick = { onNavigateTab(4) }, modifier = Modifier.fillMaxWidth()) {
                Text("Tasks, Research, Slides & Approvals")
            }
        }
    }
}

@Composable
private fun StatCard(label: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier = modifier) {
        Column(modifier = Modifier.padding(14.dp)) {
            Text(label, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.height(4.dp))
            Text(value, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
        }
    }
}
