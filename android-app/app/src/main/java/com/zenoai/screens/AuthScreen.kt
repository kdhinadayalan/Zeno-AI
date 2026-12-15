package com.zenoai.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.zenoai.data.TokenResponse
import com.zenoai.network.ApiClient
import kotlinx.coroutines.launch

@Composable
fun AuthScreen(api: ApiClient, onAuthenticated: () -> Unit) {
    val scope = rememberCoroutineScope()
    var isRegister by remember { mutableStateOf(false) }
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var serverUrl by remember { mutableStateOf(api.baseUrl) }
    var showServerField by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        contentAlignment = Alignment.Center
    ) {
        Card(
            shape = RoundedCornerShape(20.dp),
            modifier = Modifier.fillMaxWidth()
        ) {
            Column(
                modifier = Modifier.padding(24.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Text(
                    text = "ZENO AI",
                    style = MaterialTheme.typography.headlineMedium,
                    fontWeight = FontWeight.Bold,
                    color = MaterialTheme.colorScheme.primary
                )
                Text(
                    text = "Personal & Business Multi-Agent Assistant",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilterChip(
                        selected = !isRegister,
                        onClick = { isRegister = false; error = null },
                        label = { Text("Sign In") }
                    )
                    FilterChip(
                        selected = isRegister,
                        onClick = { isRegister = true; error = null },
                        label = { Text("Register") }
                    )
                }

                if (isRegister) {
                    OutlinedTextField(
                        value = name,
                        onValueChange = { name = it },
                        label = { Text("Full Name") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                }

                OutlinedTextField(
                    value = email,
                    onValueChange = { email = it },
                    label = { Text("Email") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )

                OutlinedTextField(
                    value = password,
                    onValueChange = { password = it },
                    label = { Text("Password") },
                    visualTransformation = PasswordVisualTransformation(),
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )

                TextButton(onClick = { showServerField = !showServerField }) {
                    Text(if (showServerField) "Hide Backend URL" else "Configure Backend URL")
                }

                if (showServerField) {
                    OutlinedTextField(
                        value = serverUrl,
                        onValueChange = { serverUrl = it },
                        label = { Text("FastAPI Base URL") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                }

                error?.let {
                    Text(
                        text = it,
                        color = MaterialTheme.colorScheme.error,
                        style = MaterialTheme.typography.bodySmall
                    )
                }

                Button(
                    onClick = {
                        scope.launch {
                            loading = true
                            error = null
                            try {
                                api.baseUrl = serverUrl
                                val path = if (isRegister) "/auth/register" else "/auth/login"
                                val payload = if (isRegister) {
                                    mapOf("name" to name.trim(), "email" to email.trim(), "password" to password)
                                } else {
                                    mapOf("email" to email.trim(), "password" to password)
                                }
                                val res = api.post<TokenResponse>(path, payload)
                                api.accessToken = res.accessToken
                                api.refreshToken = res.refreshToken
                                onAuthenticated()
                            } catch (ex: Exception) {
                                error = ex.message ?: "Authentication failed"
                            } finally {
                                loading = false
                            }
                        }
                    },
                    enabled = !loading,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(if (loading) "Connecting..." else if (isRegister) "Create Account" else "Sign In")
                }
            }
        }
    }
}
