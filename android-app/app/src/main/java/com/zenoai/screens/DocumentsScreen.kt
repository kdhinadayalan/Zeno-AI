package com.zenoai.screens

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.zenoai.data.DocumentDto
import com.zenoai.network.ApiClient
import kotlinx.coroutines.launch
import java.io.File

@Composable
fun DocumentsScreen(api: ApiClient) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()

    var docs by remember { mutableStateOf<List<DocumentDto>>(emptyList()) }
    var selectedDoc by remember { mutableStateOf<DocumentDto?>(null) }
    var question by remember { mutableStateOf("") }
    var answer by remember { mutableStateOf<String?>(null) }
    var statusMsg by remember { mutableStateOf<String?>(null) }

    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri: Uri? ->
        if (uri != null) {
            scope.launch {
                try {
                    val tempFile = File(ctx.cacheDir, "upload_${System.currentTimeMillis()}.pdf")
                    ctx.contentResolver.openInputStream(uri)?.use { input ->
                        tempFile.outputStream().use { out -> input.copyTo(out) }
                    }
                    val mime = ctx.contentResolver.getType(uri) ?: "application/octet-stream"
                    val uploaded = api.uploadFile<DocumentDto>("/documents", "file", tempFile, mime)
                    docs = listOf(uploaded) + docs
                    selectedDoc = uploaded
                    statusMsg = "Indexed ${uploaded.filename}"
                } catch (ex: Exception) {
                    statusMsg = ex.message
                }
            }
        }
    }

    LaunchedEffect(Unit) {
        try {
            docs = api.get("/documents")
        } catch (_: Exception) {
        }
    }

    Column(modifier = Modifier.fillMaxSize().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("Documents (RAG)", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
            Button(onClick = {
                picker.launch(arrayOf("application/pdf", "text/plain", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))
            }) {
                Text("Upload")
            }
        }

        statusMsg?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary) }

        if (selectedDoc != null) {
            Card(modifier = Modifier.fillMaxWidth()) {
                Column(modifier = Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Ask: ${selectedDoc!!.filename}", fontWeight = FontWeight.SemiBold)
                    OutlinedTextField(
                        value = question,
                        onValueChange = { question = it },
                        label = { Text("Question...") },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = {
                            scope.launch {
                                val res = api.post<Map<String, Any>>(
                                    "/documents/${selectedDoc!!.id}/ask",
                                    mapOf("question" to question, "language" to "en")
                                )
                                answer = res["answer"]?.toString()
                            }
                        }) { Text("Ask Document") }
                        TextButton(onClick = { selectedDoc = null; answer = null }) { Text("Back") }
                    }
                    answer?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                }
            }
        }

        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(docs) { doc ->
                Card(onClick = { selectedDoc = doc; answer = null }, modifier = Modifier.fillMaxWidth()) {
                    Column(modifier = Modifier.padding(12.dp)) {
                        Text(doc.filename, fontWeight = FontWeight.SemiBold)
                        Text("${doc.pageCount} pages/slides | ${doc.status}", style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}
