package com.zenoai.network

import android.content.Context
import android.content.SharedPreferences
import com.google.gson.Gson
import com.google.gson.reflect.TypeToken
import com.zenoai.BuildConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.asRequestBody
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File
import java.util.concurrent.TimeUnit

class ApiClient(context: Context) {
    private val prefs: SharedPreferences =
        context.getSharedPreferences("zeno_prefs", Context.MODE_PRIVATE)
    val gson = Gson()
    private val jsonMedia = "application/json; charset=utf-8".toMediaType()

    private val client = OkHttpClient.Builder()
        .connectTimeout(20, TimeUnit.SECONDS)
        .readTimeout(45, TimeUnit.SECONDS)
        .writeTimeout(45, TimeUnit.SECONDS)
        .build()

    var baseUrl: String
        get() = prefs.getString("base_url", BuildConfig.DEFAULT_BASE_URL) ?: BuildConfig.DEFAULT_BASE_URL
        set(value) {
            prefs.edit().putString("base_url", value.trimEnd('/')).apply()
        }

    var accessToken: String?
        get() = prefs.getString("access_token", null)
        set(value) {
            prefs.edit().putString("access_token", value).apply()
        }

    var refreshToken: String?
        get() = prefs.getString("refresh_token", null)
        set(value) {
            prefs.edit().putString("refresh_token", value).apply()
        }

    fun clearSession() {
        prefs.edit().remove("access_token").remove("refresh_token").apply()
    }

    suspend inline fun <reified T> get(path: String): T = request("GET", path, null)

    suspend inline fun <reified T> post(path: String, bodyObj: Any? = null): T =
        request("POST", path, bodyObj)

    suspend inline fun <reified T> patch(path: String, bodyObj: Any? = null): T =
        request("PATCH", path, bodyObj)

    suspend fun delete(path: String) {
        requestRaw("DELETE", path, null)
    }

    suspend inline fun <reified T> request(method: String, path: String, bodyObj: Any?): T {
        val raw = requestRaw(method, path, bodyObj)
        val type = object : TypeToken<T>() {}.type
        return gson.fromJson(raw, type)
    }

    suspend fun requestRaw(method: String, path: String, bodyObj: Any?): String =
        withContext(Dispatchers.IO) {
            val builder = Request.Builder().url("${baseUrl}${path}")
            accessToken?.let { builder.header("Authorization", "Bearer $it") }

            if (method == "GET" || method == "DELETE") {
                builder.method(method, null)
            } else {
                val json = if (bodyObj != null) gson.toJson(bodyObj) else "{}"
                builder.method(method, json.toRequestBody(jsonMedia))
            }

            client.newCall(builder.build()).execute().use { resp ->
                val text = resp.body?.string().orEmpty()
                if (!resp.isSuccessful) {
                    throw RuntimeException("API ${resp.code}: $text")
                }
                text
            }
        }

    suspend inline fun <reified T> uploadFile(
        path: String,
        fieldName: String,
        file: File,
        mimeType: String,
        fields: Map<String, String> = emptyMap()
    ): T {
        val raw = uploadFileRaw(path, fieldName, file, mimeType, fields)
        val type = object : TypeToken<T>() {}.type
        return gson.fromJson(raw, type)
    }

    suspend fun uploadFileRaw(
        path: String,
        fieldName: String,
        file: File,
        mimeType: String,
        fields: Map<String, String> = emptyMap()
    ): String = withContext(Dispatchers.IO) {
        val mpBuilder = MultipartBody.Builder().setType(MultipartBody.FORM)
        fields.forEach { (k, v) -> mpBuilder.addFormDataPart(k, v) }
        mpBuilder.addFormDataPart(
            fieldName,
            file.name,
            file.asRequestBody(mimeType.toMediaType())
        )
        val builder = Request.Builder()
            .url("${baseUrl}${path}")
            .post(mpBuilder.build())
        accessToken?.let { builder.header("Authorization", "Bearer $it") }

        client.newCall(builder.build()).execute().use { resp ->
            val text = resp.body?.string().orEmpty()
            if (!resp.isSuccessful) {
                throw RuntimeException("Upload ${resp.code}: $text")
            }
            text
        }
    }
}
