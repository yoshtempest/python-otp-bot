package com.otpbot.mimic.shell;

import com.otpbot.mimic.shell.IShellCallback;
import com.otpbot.mimic.shell.IShellProcess;

interface IShellService {
    String run(String command);
    IShellProcess start(String command, IShellCallback callback);
}
