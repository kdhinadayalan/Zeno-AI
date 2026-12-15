package com.zenoai.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.zenoai.data.*
import com.zenoai.network.ApiClient

@Composable
fun HomeScreen(
    api: ApiClient,
    user: UserProfile?,
    onNavigateTab: (Int) -> Unit
) {
    var docCount by remember { mutableIntStateOf(0) }
    var taskCount by remember { mutableIntStateOf(0) }
    var recCount by remember { mutableIntStateOf(0) }
    var approvalCount by remember { mutableIntStateOf(0) }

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
                Column(modifier = Modifier.padding(16.dp)) {
                    Text(
                        text = "Welcome, ${user?.name ?: "Executive"}",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        text = "Connected to the shared ZENO AI backend & multi-agent orchestrator.",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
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
            Button(onClick = { onNavigateTab(1) }, modifier = Modifier.fillMaxWidth()) {
                Text("Open Voice & AI Assistant (EN / தமிழ்)")
            }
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
                Text("Tasks, Business KPIs & Approvals")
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
