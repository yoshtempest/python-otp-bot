package com.otpbot.mimic.shell;

interface IShellCallback {
    void onLine(String line);
    void onEnd(int exitCode);
}
