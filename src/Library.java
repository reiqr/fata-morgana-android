package org.github.krkr2;

import android.content.Context;
import android.content.res.AssetManager;
import java.io.*;
import java.util.ArrayList;
import java.nio.charset.StandardCharsets;
import java.security.*;

final class Library {
    static final String[] ID={"main","requiem","ninki","ninki2","oyabake1","oyabake2","vegetable"};
    static final String[] NAME={"本篇","纯真的安魂曲","人气投票 Ⅰ","人气投票 Ⅱ","Oyabake Ⅰ","Oyabake Ⅱ","胡萝卜蛋糕"};
    interface Progress {void update(int percentage);}
    private static final class Resource {
        final String hash;
        final long length;
        final File dest;
        Resource(String line,File dir){
            String[] split=line.split(" ",3);
            hash=split[0];length=Long.parseLong(split[1]);dest=new File(dir,split[2]);
        }
    }
    private static void makeDir(File dir)throws IOException{
        if(!dir.isDirectory()&&!dir.mkdirs())throw new IOException("无法创建游戏目录");
    }
    static void prepare(Context context,int i,Progress progress)throws IOException{
        AssetManager assets=context.getAssets();
        File dir=new File(context.getFilesDir(),"novels/"+ID[i]);
        makeDir(new File(dir,"fonts"));
        makeDir(new File(context.getCacheDir(),ID[i]));
        File ready=new File(dir,".installed");
        byte[] index;
        try(InputStream is=assets.open(ID[i]+".lst")){index=read(is);}
        String version=hex(hash().digest(index));
        boolean current=false;
        if(ready.isFile())try(FileInputStream file=new FileInputStream(ready)){
            current=version.equals(new String(read(file),StandardCharsets.UTF_8));
        }
        ArrayList<Resource> pending=new ArrayList<>();
        long total=0;
        for(String line:new String(index,StandardCharsets.UTF_8).split("\n")){
            Resource f=new Resource(line,dir);
            if(current && f.dest.isFile()&&f.dest.length()==f.length)continue;
            pending.add(f);total+=f.length;
        }
        if(dir.getUsableSpace()<total)throw new IOException("可用空间不足，首次进入需要约 "+((total+1048575)/1048576)+" MB。");
        byte[] buffer=new byte[512*1024];
        long copied=0;int last=-1;
        for(Resource f:pending){
            MessageDigest digest=hash();
            File tmp=new File(f.dest.getPath()+".part");
            try{
                try(InputStream in=assets.open("pool/"+f.hash,AssetManager.ACCESS_STREAMING);
                    FileOutputStream out=new FileOutputStream(tmp)){
                    int n;
                    while((n=in.read(buffer))!=-1){
                        out.write(buffer,0,n);digest.update(buffer,0,n);copied+=n;
                        int pc=(int)(copied*100/total);
                        if(pc!=last){progress.update(pc);last=pc;}
                    }
                }
                if(tmp.length()!=f.length || !hex(digest.digest()).equals(f.hash))
                    throw new IOException("资源校验失败："+f.dest.getName());
                if(!tmp.renameTo(f.dest))throw new IOException("资源写入失败："+f.dest.getName());
            }finally{if(tmp.exists())tmp.delete();}
        }
        for(String name:new String[]{"patch.tjs","Override2.tjs","AfterInit2.tjs"}){
            try(InputStream s=assets.open(name);FileOutputStream o=new FileOutputStream(new File(dir,name))){o.write(read(s));}
        }
        if(!current)try(FileOutputStream out=new FileOutputStream(ready)){out.write(version.getBytes(StandardCharsets.UTF_8));}
    }
    private static byte[] read(InputStream s)throws IOException{
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        byte[] buf=new byte[16384];int n;
        while((n=s.read(buf))!=-1)out.write(buf,0,n);
        return out.toByteArray();
    }
    private static MessageDigest hash(){
        try{return MessageDigest.getInstance("SHA-256");}catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
    }
    private static String hex(byte[] hash){
        StringBuilder s=new StringBuilder();
        for(byte b:hash)s.append(Character.forDigit((b>>4)&15,16)).append(Character.forDigit(b&15,16));
        return s.toString();
    }
}
