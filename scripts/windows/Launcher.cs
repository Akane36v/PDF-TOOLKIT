using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;

internal static class Program
{
    [STAThread]
    private static void Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string instance;
        using (var hash = SHA256.Create())
        {
            instance = @"Local\PDFToolkit-" + Convert.ToBase64String(
                hash.ComputeHash(Encoding.UTF8.GetBytes(root.ToUpperInvariant())))
                .Replace('/', '_');
        }

        using (var openRequest = new EventWaitHandle(false, EventResetMode.AutoReset, instance + "-Open"))
        {
            bool created;
            using (new Mutex(false, instance, out created))
            {
                if (!created)
                {
                    openRequest.Set();
                    return;
                }

                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                using (var window = new LauncherWindow(root, openRequest))
                    Application.Run(window);
            }
        }
    }
}

internal sealed class LauncherWindow : Form
{
    private const string ReadyPrefix = "PDF_TOOLKIT_READY ";
    private readonly string root;
    private readonly EventWaitHandle openRequest;
    private readonly Label status;
    private readonly TextBox address;
    private readonly Button openButton;
    private readonly Queue<string> recentErrors = new Queue<string>();
    private RegisteredWaitHandle openRegistration;
    private Process server;
    private bool stopping;

    public LauncherWindow(string root, EventWaitHandle openRequest)
    {
        this.root = root;
        this.openRequest = openRequest;
        Text = "PDF Toolkit";
        AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(390, 162);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;

        status = new Label { Text = "Iniciando PDF Toolkit…", Location = new Point(18, 18), Size = new Size(352, 40) };
        address = new TextBox { Location = new Point(18, 64), Width = 352, ReadOnly = true, AccessibleName = "Dirección local" };
        openButton = new Button { Text = "Abrir en el navegador", Location = new Point(18, 112), Size = new Size(159, 30), Enabled = false };
        var closeButton = new Button { Text = "Cerrar", Location = new Point(290, 112), Size = new Size(80, 30) };
        openButton.Click += delegate { OpenBrowser(); };
        closeButton.Click += delegate { Close(); };
        Controls.AddRange(new Control[] { status, address, openButton, closeButton });
    }

    protected override void OnShown(EventArgs e)
    {
        base.OnShown(e);
        openRegistration = ThreadPool.RegisterWaitForSingleObject(
            openRequest, delegate { UpdateWindow(OpenBrowser); }, null, Timeout.Infinite, false);
        StartServer();
    }

    private void StartServer()
    {
        string python = Path.Combine(root, @".venv\Scripts\pythonw.exe");
        string frontend = Path.Combine(root, @"frontend\dist\index.html");
        if (!File.Exists(python) || !File.Exists(frontend))
        {
            ShowFailure("Ejecuta scripts\\setup.bat para reparar la instalación de PDF Toolkit.");
            return;
        }

        var startInfo = new ProcessStartInfo(python, "-m app --desktop")
        {
            WorkingDirectory = Path.Combine(root, "backend"),
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardInput = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8
        };
        startInfo.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";

        var process = new Process { StartInfo = startInfo };
        process.OutputDataReceived += delegate(object sender, DataReceivedEventArgs e)
        {
            string line = e.Data;
            int port;
            if (line != null && line.StartsWith(ReadyPrefix, StringComparison.Ordinal)
                && Int32.TryParse(line.Substring(ReadyPrefix.Length), out port)
                && port >= 1 && port <= 65535)
                UpdateWindow(delegate { ServerReady(port); });
        };
        process.ErrorDataReceived += delegate(object sender, DataReceivedEventArgs e)
        {
            if (String.IsNullOrWhiteSpace(e.Data))
                return;
            lock (recentErrors)
            {
                if (recentErrors.Count == 6)
                    recentErrors.Dequeue();
                recentErrors.Enqueue(e.Data);
            }
        };

        try
        {
            process.Start();
        }
        catch (System.ComponentModel.Win32Exception error)
        {
            process.Dispose();
            ShowFailure(error.Message);
            return;
        }

        server = process;
        process.BeginOutputReadLine();
        process.BeginErrorReadLine();
        ThreadPool.QueueUserWorkItem(delegate
        {
            process.WaitForExit();
            UpdateWindow(ServerExited);
        });
    }

    private void ServerReady(int port)
    {
        if (stopping || server == null || server.HasExited)
            return;
        address.Text = "http://127.0.0.1:" + port + "/";
        status.Text = "PDF Toolkit está abierto. Usa Cerrar para detenerlo.";
        openButton.Enabled = true;
        OpenBrowser();
    }

    private void OpenBrowser()
    {
        if (!openButton.Enabled)
        {
            if (!stopping)
                Activate();
            return;
        }
        try
        {
            using (Process.Start(new ProcessStartInfo(address.Text) { UseShellExecute = true })) { }
        }
        catch (System.ComponentModel.Win32Exception)
        {
            status.Text = "Abre esta dirección en tu navegador.";
            address.SelectAll();
            address.Focus();
        }
    }

    private void ServerExited()
    {
        server.Dispose();
        server = null;
        if (stopping)
        {
            Close();
            return;
        }

        string details;
        lock (recentErrors)
            details = String.Join(Environment.NewLine, recentErrors.ToArray());
        ShowFailure(details);
    }

    private void ShowFailure(string details)
    {
        status.Text = "PDF Toolkit se detuvo. Cierra esta ventana para volver a abrirlo.";
        address.Clear();
        openButton.Enabled = false;
        string message = String.IsNullOrWhiteSpace(details) ? status.Text : details;
        MessageBox.Show(this, message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
    }

    private void UpdateWindow(Action update)
    {
        try
        {
            BeginInvoke(update);
        }
        catch (InvalidOperationException)
        {
            // The window has already closed.
        }
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        base.OnFormClosing(e);
        if (e.Cancel || server == null || server.HasExited)
            return;

        e.Cancel = e.CloseReason == CloseReason.UserClosing;
        if (stopping)
            return;
        stopping = true;
        status.Text = "Cerrando PDF Toolkit...";
        openButton.Enabled = false;
        try
        {
            server.StandardInput.Close();
        }
        catch (IOException)
        {
            // The backend closed its end of the pipe.
        }
    }

    protected override void OnFormClosed(FormClosedEventArgs e)
    {
        if (openRegistration != null)
            openRegistration.Unregister(null);
        base.OnFormClosed(e);
    }
}
