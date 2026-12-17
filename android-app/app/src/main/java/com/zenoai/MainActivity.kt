package com.zenoai

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Chat
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.Headphones
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Menu
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import com.zenoai.data.UserProfile
import com.zenoai.network.ApiClient
import com.zenoai.screens.*
import com.zenoai.ui.theme.ZenoTheme
import com.zenoai.voice.VoiceHelper

class MainActivity : ComponentActivity() {
    private lateinit var voiceHelper: VoiceHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val api = ApiClient(applicationContext)
        voiceHelper = VoiceHelper(applicationContext)

        setContent {
            var darkTheme by remember { mutableStateOf(true) }
            var loggedIn by remember { mutableStateOf(api.accessToken != null) }
            var userProfile by remember { mutableStateOf<UserProfile?>(null) }

            LaunchedEffect(loggedIn) {
                if (loggedIn) {
                    try {
                        val me = api.get<UserProfile>("/me")
                        userProfile = me
                        darkTheme = me.settings?.theme != "light"
                    } catch (_: Exception) {
                        api.clearSession()
                        loggedIn = false
                    }
                }
            }

            ZenoTheme(darkTheme = darkTheme) {
                Surface(modifier = Modifier.fillMaxSize()) {
                    if (!loggedIn) {
                        AuthScreen(api = api, onAuthenticated = { loggedIn = true })
                    } else {
                        ZenoMainScaffold(
                            api = api,
                            voice = voiceHelper,
                            user = userProfile,
                            darkTheme = darkTheme,
                            onToggleTheme = { darkTheme = !darkTheme },
                            onLogout = {
                                api.clearSession()
                                userProfile = null
                                loggedIn = false
                            }
                        )
                    }
                }
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        voiceHelper.shutdown()
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ZenoMainScaffold(
    api: ApiClient,
    voice: VoiceHelper,
    user: UserProfile?,
    darkTheme: Boolean,
    onToggleTheme: () -> Unit,
    onLogout: () -> Unit
) {
    var selectedTab by remember { mutableIntStateOf(0) }
    val tabs = listOf("Home", "Assistant", "Listen", "Docs", "More")

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("ZENO AI") },
                actions = {
                    TextButton(onClick = onToggleTheme) {
                        Text(if (darkTheme) "Light" else "Dark")
                    }
                    TextButton(onClick = onLogout) {
                        Text("Sign Out")
                    }
                }
            )
        },
        bottomBar = {
            NavigationBar {
                tabs.forEachIndexed { idx, label ->
                    val icon = when (idx) {
                        0 -> Icons.Default.Home
                        1 -> Icons.AutoMirrored.Filled.Chat
                        2 -> Icons.Default.Headphones
                        3 -> Icons.Default.Description
                        else -> Icons.Default.Menu
                    }
                    NavigationBarItem(
                        selected = selectedTab == idx,
                        onClick = { selectedTab = idx },
                        icon = { Icon(icon, contentDescription = label) },
                        label = { Text(label) }
                    )
                }
            }
        }
    ) { padding ->
        Box(modifier = Modifier.fillMaxSize().padding(padding)) {
            when (selectedTab) {
                0 -> HomeScreen(api = api, voice = voice, user = user, onNavigateTab = { selectedTab = it })
                1 -> AssistantScreen(api = api, voice = voice)
                2 -> ListenExplainScreen(api = api)
                3 -> DocumentsScreen(api = api)
                else -> MoreScreen(api = api)
            }
        }
    }
}
