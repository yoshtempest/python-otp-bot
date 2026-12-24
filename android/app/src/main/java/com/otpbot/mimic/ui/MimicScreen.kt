package com.otpbot.mimic.ui

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.otpbot.mimic.MimicRuntime
import com.otpbot.mimic.MimicStatus
import com.otpbot.mimic.floating.FloatingControlsService
import com.otpbot.mimic.recording.RecordingSummary
import com.otpbot.mimic.shell.ShellAccess
import com.otpbot.mimic.shell.ShellMode
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MimicScreen() {
    val context = LocalContext.current
    val status by MimicRuntime.status.collectAsStateWithLifecycle()
    val recordings by MimicRuntime.recordings.collectAsStateWithLifecycle()
    val selected by MimicRuntime.selectedRecording.collectAsStateWithLifecycle()
    val eventCount by MimicRuntime.eventCount.collectAsStateWithLifecycle()
    val accessibility by MimicRuntime.accessibilityConnected.collectAsStateWithLifecycle()
    val floating by FloatingControlsService.running.collectAsStateWithLifecycle()
    val shellMode by ShellAccess.mode.collectAsStateWithLifecycle()
    val shellError by ShellAccess.lastError.collectAsStateWithLifecycle()

    var overlayGranted by remember { mutableStateOf(Settings.canDrawOverlays(context)) }
    var notificationsGranted by remember {
        mutableStateOf(
            Build.VERSION.SDK_INT < 33 ||
                ContextCompat.checkSelfPermission(
                    context,
                    Manifest.permission.POST_NOTIFICATIONS,
                ) == PackageManager.PERMISSION_GRANTED,
        )
    }
    var name by rememberSaveable { mutableStateOf(MimicRuntime.defaultRecordingName()) }

    val notificationLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { granted -> notificationsGranted = granted }

    LifecycleEventEffect(Lifecycle.Event.ON_RESUME) {
        overlayGranted = Settings.canDrawOverlays(context)
        MimicRuntime.refreshRecordings()
        ShellAccess.refreshAsync()
    }

    val toast: (String) -> Unit = { message ->
        Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
    }

    Scaffold(
        topBar = { TopAppBar(title = { Text("Mímico OTP") }) },
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 16.dp),
            contentPadding = PaddingValues(vertical = 16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item { StatusCard(status, eventCount, accessibility) }

            item {
                PermissionsCard(
                    accessibilityGranted = accessibility,
                    overlayGranted = overlayGranted,
                    notificationsGranted = notificationsGranted,
                    onAccessibility = {
                        context.startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                    },
                    onOverlay = {
                        context.startActivity(
                            Intent(
                                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                Uri.parse("package:${context.packageName}"),
                            ),
                        )
                    },
                    onNotifications = {
                        if (Build.VERSION.SDK_INT >= 33) {
                            notificationLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                        }
                    },
                )
            }

            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !accessibility) {
                item {
                    RestrictedSettingsCard(
                        onAccessibility = {
                            context.startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                        },
                        onAppInfo = {
                            context.startActivity(
                                Intent(
                                    Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                    Uri.parse("package:${context.packageName}"),
                                ),
                            )
                        },
                    )
                }
            }

            item {
                CompatibilityCard(
                    shellMode = shellMode,
                    error = shellError,
                    onShizuku = { ShellAccess.requestShizukuPermission() },
                    onRoot = { ShellAccess.testRootAsync() },
                )
            }

            item {
                val canRecord = status is MimicStatus.Idle && (
                    (Build.VERSION.SDK_INT >= 34 && accessibility) ||
                        shellMode != ShellMode.NONE
                    )
                RecordingCard(
                    name = name,
                    onNameChange = { name = it },
                    status = status,
                    canRecord = canRecord,
                    onRecord = {
                        if (MimicRuntime.startRecording(name)) {
                            name = MimicRuntime.defaultRecordingName()
                        } else {
                            toast("Não foi possível gravar: ative acessibilidade (14+) ou Shizuku/root.")
                        }
                    },
                    onStop = { MimicRuntime.stopEverything() },
                )
            }

            item {
                FloatingCard(
                    running = floating,
                    overlayGranted = overlayGranted,
                    onStart = {
                        if (!overlayGranted) {
                            toast("Conceda a permissão de sobreposição primeiro.")
                        } else {
                            ContextCompat.startForegroundService(
                                context,
                                Intent(context, FloatingControlsService::class.java),
                            )
                        }
                    },
                    onStop = {
                        context.stopService(Intent(context, FloatingControlsService::class.java))
                    },
                )
            }

            item {
                RecordingsCard(
                    recordings = recordings,
                    selected = selected,
                    enabled = status is MimicStatus.Idle && accessibility,
                    onSelect = { MimicRuntime.selectRecording(it) },
                    onPlay = {
                        if (!MimicRuntime.play(it)) {
                            toast("Não foi possível reproduzir esta gravação.")
                        }
                    },
                    onDelete = { MimicRuntime.delete(it) },
                )
            }

            if (Build.VERSION.SDK_INT < 34) {
                item { ApiWarningCard() }
            }
        }
    }
}

@Composable
private fun StatusCard(
    status: MimicStatus,
    eventCount: Int,
    accessibilityGranted: Boolean,
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text("Status", style = MaterialTheme.typography.titleMedium)
            Text(statusLabel(status), style = MaterialTheme.typography.bodyLarge)
            if (status is MimicStatus.Recording) {
                Text("$eventCount evento(s) gravado(s)", style = MaterialTheme.typography.bodySmall)
            }
            Text(
                if (accessibilityGranted) {
                    "Serviço de acessibilidade conectado."
                } else {
                    "Serviço de acessibilidade desconectado."
                },
                style = MaterialTheme.typography.bodySmall,
                color = if (accessibilityGranted) {
                    MaterialTheme.colorScheme.primary
                } else {
                    MaterialTheme.colorScheme.onSurfaceVariant
                },
            )
        }
    }
}

@Composable
private fun PermissionsCard(
    accessibilityGranted: Boolean,
    overlayGranted: Boolean,
    notificationsGranted: Boolean,
    onAccessibility: () -> Unit,
    onOverlay: () -> Unit,
    onNotifications: () -> Unit,
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text("Permissões", style = MaterialTheme.typography.titleMedium)
            PermissionRow(
                title = "Acessibilidade",
                detail = "Necessária para gravar e reproduzir.",
                granted = accessibilityGranted,
                actionLabel = "Abrir",
                onAction = onAccessibility,
            )
            HorizontalDivider()
            PermissionRow(
                title = "Sobreposição",
                detail = "Necessária para os controles flutuantes.",
                granted = overlayGranted,
                actionLabel = "Abrir",
                onAction = onOverlay,
            )
            HorizontalDivider()
            PermissionRow(
                title = "Notificações",
                detail = "Mostra o aviso dos controles flutuantes.",
                granted = notificationsGranted,
                actionLabel = "Pedir",
                onAction = onNotifications,
            )
        }
    }
}

/**
 * Passo a passo das "configurações restritas" (Android 13+).
 *
 * O sistema bloqueia a acessibilidade de APKs instalados fora da loja e não
 * permite que o próprio app libere isso; só dá para abrir as telas certas.
 */
@Composable
private fun RestrictedSettingsCard(
    onAccessibility: () -> Unit,
    onAppInfo: () -> Unit,
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(
                "Acessibilidade bloqueada? Permita configurações restritas",
                style = MaterialTheme.typography.titleMedium,
            )
            Text(
                "No Android 13 ou superior, apps instalados por APK precisam desta liberação uma vez.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text(
                "1. Abra a acessibilidade e tente ativar o Mímico OTP. Se aparecer " +
                    "\"Configuração restrita\", feche o aviso. Sem essa tentativa, a opção " +
                    "do passo 3 não aparece.",
                style = MaterialTheme.typography.bodyMedium,
            )
            OutlinedButton(onClick = onAccessibility) {
                Text("Abrir acessibilidade")
            }
            Text(
                "2. Abra as informações do app.",
                style = MaterialTheme.typography.bodyMedium,
            )
            OutlinedButton(onClick = onAppInfo) {
                Text("Abrir informações do app")
            }
            Text(
                "3. Toque no menu ⋮ (canto superior direito) e em \"Permitir " +
                    "configurações restritas\". Confirme com a senha ou digital.",
                style = MaterialTheme.typography.bodyMedium,
            )
            Text(
                "4. Volte à acessibilidade e ative o Mímico OTP. Este tutorial some " +
                    "quando o serviço conectar.",
                style = MaterialTheme.typography.bodyMedium,
            )
            Text(
                "O nome e o lugar da opção podem variar conforme a marca do aparelho.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun PermissionRow(
    title: String,
    detail: String,
    granted: Boolean,
    actionLabel: String,
    onAction: () -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Column(modifier = Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.titleSmall)
            Text(
                if (granted) "Concedida" else detail,
                style = MaterialTheme.typography.bodySmall,
                color = if (granted) {
                    MaterialTheme.colorScheme.primary
                } else {
                    MaterialTheme.colorScheme.onSurfaceVariant
                },
            )
        }
        OutlinedButton(onClick = onAction, enabled = !granted) {
            Text(if (granted) "OK" else actionLabel)
        }
    }
}

@Composable
private fun RecordingCard(
    name: String,
    onNameChange: (String) -> Unit,
    status: MimicStatus,
    canRecord: Boolean,
    onRecord: () -> Unit,
    onStop: () -> Unit,
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text("Nova gravação", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(
                value = name,
                onValueChange = onNameChange,
                modifier = Modifier.fillMaxWidth(),
                label = { Text("Nome da gravação") },
                singleLine = true,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = onRecord, enabled = canRecord) {
                    Text("Gravar")
                }
                OutlinedButton(onClick = onStop, enabled = status !is MimicStatus.Idle) {
                    Text("Parar")
                }
            }
        }
    }
}

@Composable
private fun FloatingCard(
    running: Boolean,
    overlayGranted: Boolean,
    onStart: () -> Unit,
    onStop: () -> Unit,
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text("Controles flutuantes", style = MaterialTheme.typography.titleMedium)
            Text(
                if (running) "Ativos sobre o jogo." else "Desligados.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(onClick = onStart, enabled = !running && overlayGranted) {
                    Text("Abrir")
                }
                OutlinedButton(onClick = onStop, enabled = running) {
                    Text("Fechar")
                }
            }
        }
    }
}

@Composable
private fun RecordingsCard(
    recordings: List<RecordingSummary>,
    selected: RecordingSummary?,
    enabled: Boolean,
    onSelect: (RecordingSummary) -> Unit,
    onPlay: (RecordingSummary) -> Unit,
    onDelete: (RecordingSummary) -> Unit,
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Text("Gravações (${recordings.size})", style = MaterialTheme.typography.titleMedium)
            if (recordings.isEmpty()) {
                Text(
                    "Nenhuma gravação ainda.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            recordings.forEach { summary ->
                val isSelected = selected?.fileName == summary.fileName
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { onSelect(summary) }
                        .padding(vertical = 8.dp),
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                summary.name,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                                style = MaterialTheme.typography.titleSmall,
                            )
                            Text(
                                "${summary.eventCount} eventos · ${formatDate(summary.updatedAt)}",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        if (isSelected) {
                            Text(
                                "Selecionada",
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.primary,
                            )
                        }
                    }
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.End,
                    ) {
                        TextButton(onClick = { onPlay(summary) }, enabled = enabled) {
                            Text("Reproduzir")
                        }
                        TextButton(onClick = { onDelete(summary) }) {
                            Text("Excluir")
                        }
                    }
                }
                HorizontalDivider()
            }
        }
    }
}

@Composable
private fun CompatibilityCard(
    shellMode: ShellMode,
    error: String?,
    onShizuku: () -> Unit,
    onRoot: () -> Unit,
) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text("Gravação em Android antigo", style = MaterialTheme.typography.titleMedium)
            Text(
                "Android 14+ usa acessibilidade. Abaixo disso, o app lê os toques via Shizuku ou root.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text(
                "Modo atual: ${shellModeLabel(shellMode)}",
                style = MaterialTheme.typography.bodySmall,
                color = if (shellMode == ShellMode.NONE) {
                    MaterialTheme.colorScheme.onSurfaceVariant
                } else {
                    MaterialTheme.colorScheme.primary
                },
            )
            if (error != null) {
                Text(
                    error,
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.error,
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = onShizuku) {
                    Text("Conceder Shizuku")
                }
                OutlinedButton(onClick = onRoot) {
                    Text("Testar root")
                }
            }
        }
    }
}

@Composable
private fun ApiWarningCard() {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            Text("Android antigo", style = MaterialTheme.typography.titleMedium)
            Text(
                "A gravação direta por acessibilidade exige Android 14 (API 34). " +
                    "Sem Shizuku/root, a reprodução continua disponível.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

private fun shellModeLabel(mode: ShellMode): String = when (mode) {
    ShellMode.NONE -> "sem shell privilegiado (só reprodução)"
    ShellMode.SHIZUKU -> "Shizuku"
    ShellMode.ROOT -> "root"
}

private fun statusLabel(status: MimicStatus): String = when (status) {
    MimicStatus.Idle -> "Parado"
    is MimicStatus.Recording -> "Gravando…"
    is MimicStatus.Playing -> "Reproduzindo \"${status.name}\" (${status.eventCount} eventos)"
}

private fun formatDate(time: Long): String =
    SimpleDateFormat("dd/MM/yyyy HH:mm", Locale.getDefault()).format(Date(time))
