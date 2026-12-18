package com.example.remoteinput.network

import org.json.JSONObject
import java.io.BufferedReader
import java.io.BufferedWriter
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.InetSocketAddress
import java.net.Socket
import java.util.concurrent.Executors

/** Sends the same mouse and keyboard actions as newline-delimited JSON to the Windows receiver. */
class LanInputClient {
    private val executor = Executors.newSingleThreadExecutor()
    @Volatile private var socket: Socket? = null
    @Volatile private var writer: BufferedWriter? = null
    @Volatile var isConnected = false
        private set

    fun connect(host: String, port: Int = DEFAULT_PORT, pin: String, callback: (Boolean, String) -> Unit) {
        disconnect()
        executor.execute {
            try {
                val newSocket = Socket()
                newSocket.connect(InetSocketAddress(host, port), 5000)
                newSocket.soTimeout = 5000
                val out = BufferedWriter(OutputStreamWriter(newSocket.getOutputStream(), Charsets.UTF_8))
                val input = BufferedReader(InputStreamReader(newSocket.getInputStream(), Charsets.UTF_8))
                out.write(JSONObject().put("type", "auth").put("pin", pin).toString())
                out.newLine(); out.flush()
                val response = input.readLine()
                if (response == null || !JSONObject(response).optBoolean("ok")) {
                    newSocket.close()
                    callback(false, "Connection rejected. Check the PIN.")
                    return@execute
                }
                newSocket.soTimeout = 0
                socket = newSocket
                writer = out
                isConnected = true
                callback(true, "Connected over Wi-Fi to $host")
            } catch (e: Exception) {
                callback(false, e.message ?: "Could not connect to PC")
            }
        }
    }

    fun send(type: String, vararg values: Pair<String, Int>) {
        if (!isConnected) return
        val event = JSONObject().put("type", type)
        values.forEach { (key, value) -> event.put(key, value) }
        executor.execute {
            try { writer?.apply { write(event.toString()); newLine(); flush() } }
            catch (_: Exception) { disconnect() }
        }
    }

    fun disconnect() {
        isConnected = false
        try { socket?.close() } catch (_: Exception) {}
        socket = null
        writer = null
    }

    companion object { const val DEFAULT_PORT = 45831 }
}
