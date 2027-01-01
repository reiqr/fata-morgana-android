package org.github.krkr2;

import android.app.AlertDialog;
import android.os.*;
import android.view.*;
import android.widget.*;
import android.graphics.drawable.GradientDrawable;
import android.text.TextUtils;
import java.io.File;
import java.util.concurrent.CountDownLatch;
import org.libsdl.app.SDLActivity;

/** Each work runs in a fresh SDL/TJS process. */
public final class GameActivity extends SDLActivity {
    private String id;
    private File root;
    private boolean resumed;
    private Prompt active;
    private AlertDialog navigation;
    private boolean fast;
    private TextView skip;
    private LinearLayout bar;
    private boolean compact;
    private FrameLayout rail;
    private TextView back,returnItem;
    private static final class Prompt {
        final CountDownLatch done=new CountDownLatch(1);
        String[] result;
        AlertDialog dialog;
        void reply(int button, String text) {
            if (result!=null) return;
            result=new String[]{Integer.toString(button),text};
            done.countDown();
        }
    }
    @Override public void onCreate(Bundle state) {
        id=getIntent().getStringExtra("title");
        root=new File(getFilesDir(),"novels/"+id);
        super.onCreate(state);
        if(mBrokenLibraries)return;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setVolumeControlStream(android.media.AudioManager.STREAM_MUSIC);
        rail=new FrameLayout(this);
        back=new TextView(this);
        back.setText("选集");
        back.setGravity(Gravity.CENTER);
        back.setTextSize(12);
        back.setTextColor(0xffead9c2);
        back.setContentDescription("返回选集");
        GradientDrawable bg=new GradientDrawable();
        bg.setColor(0x85201b22);
        bg.setStroke(1,0x698f7761);
        bg.setCornerRadius(dp(4));
        back.setBackground(bg);
        back.setOnClickListener(v->{
            if(compact)bar.setVisibility(bar.isShown()?View.GONE:View.VISIBLE);
            else leave();
        });
        rail.addView(back,new FrameLayout.LayoutParams(dp(48),dp(48),Gravity.TOP|Gravity.CENTER_HORIZONTAL));
        bar=new LinearLayout(this);
        bar.setOrientation(LinearLayout.VERTICAL);
        String[] names={"存档","读档","设置"};
        for(int i=0;i<names.length;i++){
            final int key=KeyEvent.KEYCODE_F6+i;
            TextView action=new TextView(this);
            action.setText(names[i]);
            action.setTextSize(13);
            action.setGravity(Gravity.CENTER);
            action.setTextColor(0xffebd9b9);
            action.setBackgroundResource(android.R.drawable.list_selector_background);
            action.setOnClickListener(v->{
                if(compact)bar.setVisibility(View.GONE);
                command(key);
            });
            bar.addView(action,new LinearLayout.LayoutParams(-1,0,1));
        }
        returnItem=new TextView(this);
        returnItem.setText("选集");
        returnItem.setTextSize(13);
        returnItem.setGravity(Gravity.CENTER);
        returnItem.setTextColor(0xffebd9b9);
        returnItem.setOnClickListener(v->{bar.setVisibility(View.GONE);leave();});
        returnItem.setVisibility(View.GONE);
        bar.addView(returnItem,new LinearLayout.LayoutParams(-1,0,1));
        rail.addView(bar,new FrameLayout.LayoutParams(-1,dp(150),Gravity.CENTER));
        skip=new TextView(this);
        skip.setText("长按\n快进");
        skip.setTextSize(11);
        skip.setTextColor(0xffb9a387);
        skip.setGravity(Gravity.CENTER);
        skip.setContentDescription("按住快进，松开停止");
        skip.setOnLongClickListener(v->{
            fast=true;
            skip.setTextColor(0xffffdb8e);
            command(KeyEvent.KEYCODE_F9);
            return true;
        });
        skip.setOnTouchListener((v,e)->{
            if(e.getActionMasked()==MotionEvent.ACTION_UP || e.getActionMasked()==MotionEvent.ACTION_CANCEL) {
                stopFast();
            }
            return false;
        });
        rail.addView(skip,new FrameLayout.LayoutParams(-1,dp(56),Gravity.BOTTOM));
        RelativeLayout.LayoutParams pos=new RelativeLayout.LayoutParams(dp(50),-1);
        pos.addRule(RelativeLayout.ALIGN_PARENT_RIGHT);
        mLayout.addView(rail,pos);
        mLayout.setOnApplyWindowInsetsListener((v,insets)->{
            positionRail(v.getWidth(),v.getHeight(),insets);
            return insets; // SDLSurface must still receive its own window insets.
        });
        mLayout.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->{
            positionRail(r-l,b-t,v.getRootWindowInsets());
        });
        CollectionActivity.immersive(this);
        mLayout.requestApplyInsets();
    }
    private void positionRail(int width,int height,WindowInsets insets){
        if(width<=0 || height<=0)return;
        int right=dp(8), top=dp(6), bottom=dp(9);
        if(insets!=null){
            if(Build.VERSION.SDK_INT>=30){
                android.graphics.Insets safe=insets.getInsets(WindowInsets.Type.displayCutout() |
                    WindowInsets.Type.systemGestures() | WindowInsets.Type.navigationBars());
                right=Math.max(right,safe.right);
                top=Math.max(top,safe.top);
                bottom=Math.max(bottom,safe.bottom);
            }else{
                DisplayCutout cut=insets.getDisplayCutout();
                if(cut!=null){
                    right=Math.max(right,cut.getSafeInsetRight());
                    top=Math.max(top,cut.getSafeInsetTop());
                    bottom=Math.max(bottom,cut.getSafeInsetBottom());
                }
                if(Build.VERSION.SDK_INT==29){
                    android.graphics.Insets gesture=insets.getSystemGestureInsets();
                    right=Math.max(right,gesture.right);
                    top=Math.max(top,gesture.top);
                    bottom=Math.max(bottom,gesture.bottom);
                }
            }
        }
        // The game is 4:3. Centre the controls in the right pillarbox, moving
        // inward only if an edge gesture or a cutout occupies that part of it.
        int gutter=Math.max(0,(width-height*4/3)/2);
        int usableHeight=height-top-bottom;
        boolean narrow=gutter<right+dp(53) || usableHeight<dp(254);
        if(compact!=narrow){
            compact=narrow;
            bar.setVisibility(compact?View.GONE:View.VISIBLE);
            bar.setBackgroundColor(compact?0xef1e1720:0);
            back.setText(compact?"菜单":"选集");
            back.setContentDescription(compact?"游戏菜单":"返回选集");
            returnItem.setVisibility(compact?View.VISIBLE:View.GONE);
        }
        if(compact || usableHeight<dp(270))stopFast();
        skip.setVisibility(compact || usableHeight<dp(270)?View.GONE:View.VISIBLE);
        int margin=compact?right:Math.max(right,(gutter-dp(50))/2);
        RelativeLayout.LayoutParams pos=(RelativeLayout.LayoutParams)rail.getLayoutParams();
        if(pos.rightMargin!=margin || pos.topMargin!=top || pos.bottomMargin!=bottom){
            pos.setMargins(0,top,margin,bottom);
            rail.setLayoutParams(pos);
        }
        // Keep the compact menu below the corner button, in the SDL window.
        FrameLayout.LayoutParams tools=(FrameLayout.LayoutParams)bar.getLayoutParams();
        int h=compact?Math.min(dp(200),Math.max(1,usableHeight-dp(52))):dp(150);
        int y=Math.max(dp(52),(usableHeight-h)/2);
        if(tools.height!=h || tools.topMargin!=y || tools.gravity!=Gravity.TOP){
            tools.height=h;
            tools.topMargin=y;
            tools.gravity=Gravity.TOP;
            bar.setLayoutParams(tools);
        }
    }
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private void command(int key){
        SDLActivity.onNativeKeyDown(key);
        SDLActivity.onNativeKeyUp(key);
    }
    private void stopFast(){
        if(fast){fast=false;skip.setTextColor(0xffb9a387);command(KeyEvent.KEYCODE_F10);}
    }
    private void leave(){
        if(navigation!=null && navigation.isShowing()) return;
        navigation=new AlertDialog.Builder(this)
            .setTitle("返回选集？")
            .setMessage("游戏将关闭。存档会保留，尚未保存的进度会丢失。")
            .setNegativeButton("继续游玩",null)
            .setPositiveButton("返回选集",(d,i)->finish()).show();
    }
    @Override protected String[] getLibraries(){return new String[]{"krkr2"};}
    public String[] launchArguments(){
        return new String[]{"--game",new File(root,"data.xp3").getAbsolutePath(),
            "--log-dir",launchLogDirectory(),"--log-max-size","2","--log-max-files","1",
            "--fps-limit","60","--","-language=zh","-ovr=yes","-anthology="+id};
    }
    public String launchLogDirectory(){return new File(getCacheDir(),id).getAbsolutePath();}
    public void onFirstFramePresented(){runOnUiThread(()->CollectionActivity.immersive(this));}
    private native boolean requestGameEscape();
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        if(e.getKeyCode()==KeyEvent.KEYCODE_BACK && !e.isFromSource(InputDevice.SOURCE_MOUSE)){
            if(e.getAction()==KeyEvent.ACTION_UP && !e.isCanceled())onBackPressed();
            return true;
        }
        return super.dispatchKeyEvent(e);
    }
    @Override public void onBackPressed(){
        if(compact&&bar.isShown()){bar.setVisibility(View.GONE);return;}
        if(mBrokenLibraries || !requestGameEscape())leave();
    }
    @Override public void onWindowFocusChanged(boolean focus){
        super.onWindowFocusChanged(focus);
        if(focus)CollectionActivity.immersive(this);
        else stopFast();
    }
    @Override public void onResume(){super.onResume();resumed=true;}
    @Override public void onPause(){
        stopFast();
        resumed=false;
        if(active!=null)active.dialog.dismiss();
        super.onPause();
    }
    @Override public void onDestroy(){
        if(navigation!=null)navigation.dismiss();
        if(active!=null)active.dialog.dismiss();
        super.onDestroy();
        android.os.Process.killProcess(android.os.Process.myPid());
    }
    // JNI callback from the SDL thread. All controls run on the Android UI thread.
    public String[] showEngineDialog(int mode,String caption,String text,String initial,String[] labels){
        if(Looper.myLooper()==Looper.getMainLooper())return null;
        Prompt p=new Prompt();
        runOnUiThread(()->{
            if(!resumed || isFinishing() || active!=null){p.reply(-1,"");return;}
            active=p;
            AlertDialog.Builder b=new AlertDialog.Builder(this)
                .setTitle(TextUtils.isEmpty(caption)?"海市蜃楼之馆":caption);
            EditText input=mode==1?new EditText(this):null;
            if(input!=null){input.setText(initial);b.setView(input);}
            String[] choices=labels==null || labels.length==0?new String[]{"确定"}:labels;
            if(mode==2 || choices.length>3)b.setItems(choices,(d,i)->p.reply(i,""));
            else{
                b.setMessage(text);
                b.setPositiveButton("OK".equals(choices[0])?"确定":choices[0],(d,i)->p.reply(0,input==null?"":input.getText().toString()));
                if(choices.length>1)b.setNegativeButton("Cancel".equals(choices[1])?"取消":choices[1],(d,i)->p.reply(1,""));
                if(choices.length>2)b.setNeutralButton(choices[2],(d,i)->p.reply(2,""));
            }
            p.dialog=b.create();
            p.dialog.setOnDismissListener(d->{active=null;p.reply(-1,"");});
            p.dialog.show();
        });
        try{p.done.await();return p.result;}
        catch(InterruptedException e){Thread.currentThread().interrupt();return null;}
    }
}
