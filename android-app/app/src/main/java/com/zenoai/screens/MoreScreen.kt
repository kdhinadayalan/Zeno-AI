package com.zenoai.screens

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.zenoai.data.ApprovalDto
import com.zenoai.data.TaskDto
import com.zenoai.network.ApiClient
import kotlinx.coroutines.launch

@Composable
fun MoreScreen(api: ApiClient) {
    val scope = rememberCoroutineScope()
    var section by remember { mutableStateOf("tasks") }
    var tasks by remember { mutableStateOf<List<TaskDto>>(emptyList()) }
    var newTaskTitle by remember { mutableStateOf("") }
    var approvals by remember { mutableStateOf<List<ApprovalDto>>(emptyList()) }
    var bizSummary by remember { mutableStateOf<Map<String, Any>?>(null) }

    // Research Studio state
    var researchQuery by remember { mutableStateOf("") }
    var researchResult by remember { mutableStateOf<Map<String, Any>?>(null) }
    var researchBusy by remember { mutableStateOf(false) }

    // Presentations Studio state
    var slideTopic by remember { mutableStateOf("") }
    var slideOutline by remember { mutableStateOf<String?>(null) }
    var slideBusy by remember { mutableStateOf(false) }

    // Agent Activity traces
    var executions by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }

    suspend fun refreshAll() {
        try {
            tasks = api.get("/tasks")
            approvals = api.get("/approvals")
            bizSummary = api.get("/business/dashboard")
            executions = api.get("/executions")
        } catch (_: Exception) {
        }
    }

    LaunchedEffect(Unit) { refreshAll() }

    Column(modifier = Modifier.fillMaxSize().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            listOf(
                "tasks" to "Tasks",
                "business" to "Business",
                "research" to "Research",
                "slides" to "Slides",
                "agents" to "Agents",
                "approvals" to "Approvals"
            ).forEach { (k, lbl) ->
                FilterChip(selected = section == k, onClick = { section = k }, label = { Text(lbl) })
            }
        }

        when (section) {
            "tasks" -> {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = newTaskTitle,
                        onValueChange = { newTaskTitle = it },
                        label = { Text("New task...") },
                        modifier = Modifier.weight(1f)
                    )
                    Button(onClick = {
                        scope.launch {
                            if (newTaskTitle.isNotBlank()) {
                                api.post<TaskDto>("/tasks", mapOf("title" to newTaskTitle.trim(), "priority" to "medium"))
                                newTaskTitle = ""
                                refreshAll()
                            }
                        }
                    }) { Text("Add") }
                }
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(tasks) { t ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Row(
                                modifier = Modifier.fillMaxWidth().padding(12.dp),
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(t.title, fontWeight = FontWeight.SemiBold)
                                    Text("Status: ${t.status} | Priority: ${t.priority}", style = MaterialTheme.typography.bodySmall)
                                }
                                if (t.status != "done") {
                                    TextButton(onClick = {
                                        scope.launch {
                                            api.patch<TaskDto>("/tasks/${t.id}", mapOf("status" to "done"))
                                            refreshAll()
                                        }
                                    }) { Text("Done") }
                                }
                            }
                        }
                    }
                }
            }

            "business" -> {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text("Business & Finance KPIs", fontWeight = FontWeight.Bold)
                        Text("Projects: ${bizSummary?.get("projects_count") ?: 0}")
                        Text("Task Completion: ${bizSummary?.get("task_completion_rate") ?: 0}%")
                        Text("Overdue Tasks: ${bizSummary?.get("overdue_count") ?: 0}")
                        val fin = bizSummary?.get("finance") as? Map<*, *>
                        Text("Income: ₹${fin?.get("total_income") ?: 0}")
                        Text("Expense: ₹${fin?.get("total_expense") ?: 0}")
                        Text("Net Cash: ₹${fin?.get("net_cash_movement") ?: 0}")
                        Text("Runway: ${fin?.get("runway_months") ?: "N/A"} months")
                    }
                }
            }

            "research" -> {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = researchQuery,
                        onValueChange = { researchQuery = it },
                        label = { Text("Research topic...") },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Button(
                        onClick = {
                            scope.launch {
                                if (researchQuery.isBlank()) return@launch
                                researchBusy = true
                                try {
                                    researchResult = api.post("/research", mapOf("query" to researchQuery.trim(), "language" to "en"))
                                } finally {
                                    researchBusy = false
                                }
                            }
                        },
                        enabled = !researchBusy
                    ) { Text(if (researchBusy) "Searching..." else "Run Research") }

                    researchResult?.let { res ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text("Findings", fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
                                Text(res["summary"]?.toString().orEmpty(), style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }
            }

            "slides" -> {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = slideTopic,
                        onValueChange = { slideTopic = it },
                        label = { Text("Presentation topic...") },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Button(
                        onClick = {
                            scope.launch {
                                if (slideTopic.isBlank()) return@launch
                                slideBusy = true
                                try {
                                    val res = api.post<Map<String, Any>>(
                                        "/presentations/generate",
                                        mapOf("topic" to slideTopic.trim(), "slide_count" to 5, "language" to "en")
                                    )
                                    slideOutline = res["outline_markdown"]?.toString()
                                } finally {
                                    slideBusy = false
                                }
                            }
                        },
                        enabled = !slideBusy
                    ) { Text(if (slideBusy) "Generating..." else "Generate .PPTX Deck") }

                    slideOutline?.let { out ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Text(out, modifier = Modifier.padding(12.dp), style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            }

            "agents" -> {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(executions) { ex ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(ex["user_prompt"]?.toString().orEmpty(), fontWeight = FontWeight.SemiBold)
                                Text(
                                    "Intent: ${ex["intent"]} | Agents: ${ex["selected_agents"]} | ${ex["total_duration_ms"]} ms",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.primary
                                )
                            }
                        }
                    }
                }
            }

            "approvals" -> {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(approvals) { app ->
                        Card(modifier = Modifier.fillMaxWidth()) {
                            Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text(app.summary, fontWeight = FontWeight.SemiBold)
                                Text("${app.actionType} | ${app.status}", style = MaterialTheme.typography.bodySmall)
                                if (app.status == "pending") {
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Button(onClick = {
                                            scope.launch {
                                                api.post<Map<String, Any>>("/approvals/${app.id}/decision", mapOf("decision" to "approve"))
                                                refreshAll()
                                            }
                                        }) { Text("Approve") }
                                        OutlinedButton(onClick = {
                                            scope.launch {
                                                api.post<Map<String, Any>>("/approvals/${app.id}/decision", mapOf("decision" to "reject"))
                                                refreshAll()
                                            }
                                        }) { Text("Reject") }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
