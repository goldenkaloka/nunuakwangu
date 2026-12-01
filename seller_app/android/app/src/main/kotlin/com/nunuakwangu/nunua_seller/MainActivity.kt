package com.nunuakwangu.nunua_seller

import android.content.Intent
import android.content.pm.PackageManager
import androidx.core.content.FileProvider
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File

class MainActivity : FlutterActivity() {

    companion object {
        private const val CHANNEL = "nunua/share"
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "shareFile" -> {
                        val bytes        = call.argument<ByteArray>("bytes")!!
                        val fileName     = call.argument<String>("fileName")!!
                        val mimeType     = call.argument<String>("mimeType")!!
                        val text         = call.argument<String>("text") ?: ""
                        val targetPkg    = call.argument<String>("targetPackage")

                        try {
                            // Write bytes to cache so FileProvider can serve them.
                            val cacheDir = File(cacheDir, "share_cache").apply { mkdirs() }
                            val file     = File(cacheDir, fileName).apply { writeBytes(bytes) }

                            val uri = FileProvider.getUriForFile(
                                this,
                                "$packageName.fileprovider",
                                file,
                            )

                            val intent = Intent(Intent.ACTION_SEND).apply {
                                type = mimeType
                                putExtra(Intent.EXTRA_STREAM, uri)
                                putExtra(Intent.EXTRA_TEXT, text)
                                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                            }

                            if (targetPkg != null) {
                                // Check the target app is installed before locking the intent.
                                val installed = try {
                                    packageManager.getPackageInfo(targetPkg, 0)
                                    true
                                } catch (_: PackageManager.NameNotFoundException) {
                                    false
                                }

                                if (installed) {
                                    intent.setPackage(targetPkg)
                                    // Grant URI permission explicitly to the target.
                                    grantUriPermission(
                                        targetPkg,
                                        uri,
                                        Intent.FLAG_GRANT_READ_URI_PERMISSION,
                                    )
                                    startActivity(intent)
                                    result.success("ok")
                                } else {
                                    // App not installed — tell Dart so it can fall back.
                                    result.error("NOT_INSTALLED", "$targetPkg is not installed", null)
                                }
                            } else {
                                // No target — open the generic chooser.
                                val chooser = Intent.createChooser(intent, null)
                                startActivity(chooser)
                                result.success("ok")
                            }
                        } catch (e: Exception) {
                            result.error("SHARE_ERROR", e.message, null)
                        }
                    }
                    else -> result.notImplemented()
                }
            }
    }
}
