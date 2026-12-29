using System;
using System.IO;
using System.Runtime.InteropServices;

class Smoke {
    const string Lib = "Accelerated";
    const CallingConvention CC = CallingConvention.Cdecl;
    [DllImport(Lib, CallingConvention=CC)] static extern IntPtr fit_open(byte[] b,int n,int substeps,int iterations,int rate);
    [DllImport(Lib, CallingConvention=CC)] static extern int fit_parts(IntPtr h);
    [DllImport(Lib, CallingConvention=CC)] static extern int fit_step_winds(IntPtr h,float[] inputs,IntPtr caps,int count,IntPtr streams,int n);
    [DllImport(Lib, CallingConvention=CC)] static extern void fit_close(IntPtr h);

    static void Main(string[] args) {
        if (RuntimeInformation.ProcessArchitecture != Architecture.Arm64) throw new Exception("Expected ARM64");
        var b = File.ReadAllBytes(args[0]);
        var h = fit_open(b,b.Length,4,0,60);
        if (h == IntPtr.Zero) throw new Exception("fit_open");
        try {
            if (fit_parts(h)!=2) throw new Exception("Expected courier pair");
            float[] options = {0,2,0,0,0,0,1,1,1.38f,1};
            for (int j=0;j<120;j++)
                if (fit_step_winds(h,options,IntPtr.Zero,0,IntPtr.Zero,0)!=0) throw new Exception("step "+j);
            Console.WriteLine("ARM64 P/Invoke PASS courier 120 ticks");
        } finally { fit_close(h); }
    }
}
