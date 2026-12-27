using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Windows.Forms;

namespace SmartStreamLauncher
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            string baseDir = AppDomain.CurrentDomain.BaseDirectory;
            string serverScript = Path.Combine(baseDir, "backend", "server.py");

            if (!File.Exists(serverScript))
            {
                MessageBox.Show(
                    "Не найден файл backend\\server.py.\nУбедитесь, что SmartStream.exe находится в корне папки SmartStream.",
                    "SmartStream — Ошибка запуска",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return;
            }

            string pythonExe = FindPython();
            if (string.IsNullOrEmpty(pythonExe))
            {
                MessageBox.Show(
                    "Не найден установленный Python (python.exe / pythonw.exe).\nУстановите Python 3 и попробуйте снова.",
                    "SmartStream — Ошибка запуска",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return;
            }

            int port = GetFreePort();
            string url = "http://127.0.0.1:" + port;

            Process serverProc = null;
            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = pythonExe,
                    Arguments = string.Format("\"{0}\" {1}", serverScript, port),
                    WorkingDirectory = baseDir,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    WindowStyle = ProcessWindowStyle.Hidden
                };
                serverProc = Process.Start(psi);

                if (!WaitForHealth(url + "/api/health", 10000))
                {
                    MessageBox.Show(
                        "Локальный сервер SmartStream не успел запуститься.",
                        "SmartStream — Ошибка запуска",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );
                    return;
                }

                string browserExe = FindChromiumBrowser();
                if (!string.IsNullOrEmpty(browserExe))
                {
                    string profileDir = Path.Combine(
                        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                        "SmartStream",
                        "profile"
                    );
                    Directory.CreateDirectory(profileDir);

                    var browserPsi = new ProcessStartInfo
                    {
                        FileName = browserExe,
                        Arguments = string.Format(
                            "--app={0} --user-data-dir=\"{1}\" --window-size=1320,840 --no-first-run --no-default-browser-check",
                            url,
                            profileDir
                        ),
                        UseShellExecute = false
                    };
                    using (Process browserProc = Process.Start(browserPsi))
                    {
                        if (browserProc != null)
                        {
                            browserProc.WaitForExit();
                        }
                    }
                }
                else
                {
                    Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
                    // Keep alive until user closes via Task Manager if no app-mode browser is found
                    serverProc.WaitForExit();
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show(
                    "Ошибка запуска SmartStream:\n" + ex.Message,
                    "SmartStream",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
            }
            finally
            {
                ShutdownServer(url, serverProc);
            }
        }

        static int GetFreePort()
        {
            var listener = new TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            int port = ((IPEndPoint)listener.LocalEndpoint).Port;
            listener.Stop();
            return port;
        }

        static string FindPython()
        {
            string[] names = { "pythonw.exe", "python.exe" };
            string pathEnv = Environment.GetEnvironmentVariable("PATH") ?? "";
            foreach (string dir in pathEnv.Split(';'))
            {
                if (string.IsNullOrWhiteSpace(dir)) continue;
                foreach (string name in names)
                {
                    try
                    {
                        string candidate = Path.Combine(dir.Trim(), name);
                        if (File.Exists(candidate) && !candidate.ToLower().Contains("windowsapps"))
                            return candidate;
                    }
                    catch { }
                }
            }

            string localPyDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Programs",
                "Python"
            );
            if (Directory.Exists(localPyDir))
            {
                foreach (string sub in Directory.GetDirectories(localPyDir))
                {
                    foreach (string name in names)
                    {
                        string candidate = Path.Combine(sub, name);
                        if (File.Exists(candidate)) return candidate;
                    }
                }
            }
            return null;
        }

        static string FindChromiumBrowser()
        {
            string[] candidates =
            {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Microsoft", "Edge", "Application", "msedge.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Microsoft", "Edge", "Application", "msedge.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Google", "Chrome", "Application", "chrome.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), "Google", "Chrome", "Application", "chrome.exe")
            };
            foreach (string path in candidates)
            {
                if (File.Exists(path)) return path;
            }
            return null;
        }

        static bool WaitForHealth(string healthUrl, int timeoutMs)
        {
            var sw = Stopwatch.StartNew();
            while (sw.ElapsedMilliseconds < timeoutMs)
            {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create(healthUrl);
                    req.Timeout = 800;
                    using (var resp = (HttpWebResponse)req.GetResponse())
                    {
                        if (resp.StatusCode == HttpStatusCode.OK)
                            return true;
                    }
                }
                catch
                {
                    Thread.Sleep(150);
                }
            }
            return false;
        }

        static void ShutdownServer(string baseUrl, Process serverProc)
        {
            try
            {
                var req = (HttpWebRequest)WebRequest.Create(baseUrl + "/api/shutdown");
                req.Method = "POST";
                req.ContentLength = 0;
                req.Timeout = 1000;
                using (req.GetResponse()) { }
            }
            catch { }

            if (serverProc != null)
            {
                try
                {
                    if (!serverProc.HasExited)
                    {
                        serverProc.WaitForExit(1000);
                        if (!serverProc.HasExited)
                            serverProc.Kill();
                    }
                }
                catch { }
            }
        }
    }
}
