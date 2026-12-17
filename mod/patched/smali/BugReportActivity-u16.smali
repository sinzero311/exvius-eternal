.class public final Lcom/exvius/local/BugReportActivity;
.super Landroid/app/Activity;
.source "BugReportActivity.java"


# static fields
.field private static final ERROR_DESCRIPTION:Ljava/lang/String; = "com.exvius.local.ERROR_DESCRIPTION"

.field private static final RECIPIENT:Ljava/lang/String; = "ffbeoffline@proton.me"

.field private static final SAVE_REPORT:I = 0x2cf

.field private static final worker:Ljava/util/concurrent/ExecutorService;


# instance fields
.field private emailOpened:Z

.field private report:Ljava/io/File;


# direct methods
.method static constructor <clinit>()V
    .locals 1

    .line 39
    new-instance v0, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda8;

    invoke-direct {v0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda8;-><init>()V

    invoke-static {v0}, Ljava/util/concurrent/Executors;->newSingleThreadExecutor(Ljava/util/concurrent/ThreadFactory;)Ljava/util/concurrent/ExecutorService;

    move-result-object v0

    sput-object v0, Lcom/exvius/local/BugReportActivity;->worker:Ljava/util/concurrent/ExecutorService;

    return-void
.end method

.method public constructor <init>()V
    .locals 0

    .line 35
    invoke-direct {p0}, Landroid/app/Activity;-><init>()V

    return-void
.end method

.method private activeCampaign()Ljava/io/File;
    .locals 1

    .line 271
    :try_start_0
    invoke-static {}, Lcom/exvius/local/SaveSlots;->active()I

    move-result v0

    invoke-static {p0, v0}, Lcom/exvius/local/SaveSlots;->campaign(Landroid/content/Context;I)Ljava/io/File;

    move-result-object v0
    :try_end_0
    .catch Ljava/lang/IllegalStateException; {:try_start_0 .. :try_end_0} :catch_0

    return-object v0

    .line 272
    :catch_0
    move-exception v0

    const/4 v0, 0x0

    return-object v0
.end method

.method private dp(I)I
    .locals 1

    .line 93
    int-to-float p1, p1

    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    invoke-virtual {v0}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v0

    iget v0, v0, Landroid/util/DisplayMetrics;->density:F

    mul-float/2addr p1, v0

    const/high16 v0, 0x3f000000    # 0.5f

    add-float/2addr p1, v0

    float-to-int p1, p1

    return p1
.end method

.method private email()V
    .locals 11

    .line 276
    const/4 v0, 0x0

    :try_start_0
    const-string v1, "androidx.core.content.FileProvider"

    invoke-static {v1}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v1

    const-string v2, "getUriForFile"

    const-class v3, Landroid/content/Context;

    const-class v4, Ljava/lang/String;

    const-class v5, Ljava/io/File;

    filled-new-array {v3, v4, v5}, [Ljava/lang/Class;

    move-result-object v3

    .line 277
    invoke-virtual {v1, v2, v3}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    new-instance v2, Ljava/lang/StringBuilder;

    invoke-direct {v2}, Ljava/lang/StringBuilder;-><init>()V

    .line 278
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->getPackageName()Ljava/lang/String;

    move-result-object v3

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v2

    const-string v3, ".fileprovider"

    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object v2

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v2

    iget-object v3, p0, Lcom/exvius/local/BugReportActivity;->report:Ljava/io/File;

    filled-new-array {p0, v2, v3}, [Ljava/lang/Object;

    move-result-object v2

    const/4 v3, 0x0

    invoke-virtual {v1, v3, v2}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Landroid/net/Uri;

    .line 279
    new-instance v2, Landroid/content/Intent;

    const-string v3, "android.intent.action.SEND"

    invoke-direct {v2, v3}, Landroid/content/Intent;-><init>(Ljava/lang/String;)V

    .line 280
    const-string v3, "application/zip"

    invoke-virtual {v2, v3}, Landroid/content/Intent;->setType(Ljava/lang/String;)Landroid/content/Intent;

    .line 281
    const-string v3, "android.intent.extra.EMAIL"

    const-string v4, "ffbeoffline@proton.me"

    filled-new-array {v4}, [Ljava/lang/String;

    move-result-object v4

    invoke-virtual {v2, v3, v4}, Landroid/content/Intent;->putExtra(Ljava/lang/String;[Ljava/lang/String;)Landroid/content/Intent;

    .line 282
    const-string v3, "android.intent.extra.SUBJECT"

    const-string v4, "FFBE Offline bug report"

    invoke-virtual {v2, v3, v4}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;

    .line 283
    const-string v3, "android.intent.extra.TEXT"

    const-string v4, "The attached ZIP contains my bug description, game diagnostics, and my active campaign save if available."

    invoke-virtual {v2, v3, v4}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;

    .line 284
    const-string v3, "android.intent.extra.STREAM"

    invoke-virtual {v2, v3, v1}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Landroid/os/Parcelable;)Landroid/content/Intent;

    .line 285
    const-string v3, "Bug report"

    invoke-static {v3, v1}, Landroid/content/ClipData;->newRawUri(Ljava/lang/CharSequence;Landroid/net/Uri;)Landroid/content/ClipData;

    move-result-object v1

    invoke-virtual {v2, v1}, Landroid/content/Intent;->setClipData(Landroid/content/ClipData;)V

    .line 286
    const/4 v1, 0x1

    invoke-virtual {v2, v1}, Landroid/content/Intent;->addFlags(I)Landroid/content/Intent;

    .line 287
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->getPackageManager()Landroid/content/pm/PackageManager;

    move-result-object v3

    .line 288
    new-instance v4, Landroid/content/Intent;

    const-string v5, "android.intent.action.SENDTO"

    const-string v6, "mailto:ffbeoffline@proton.me"

    invoke-static {v6}, Landroid/net/Uri;->parse(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v6

    invoke-direct {v4, v5, v6}, Landroid/content/Intent;-><init>(Ljava/lang/String;Landroid/net/Uri;)V

    .line 289
    new-instance v5, Ljava/util/LinkedHashMap;

    invoke-direct {v5}, Ljava/util/LinkedHashMap;-><init>()V

    .line 290
    const/high16 v6, 0x10000

    invoke-virtual {v3, v4, v6}, Landroid/content/pm/PackageManager;->queryIntentActivities(Landroid/content/Intent;I)Ljava/util/List;

    move-result-object v7

    invoke-interface {v7}, Ljava/util/List;->iterator()Ljava/util/Iterator;

    move-result-object v7

    :cond_0
    :goto_0
    invoke-interface {v7}, Ljava/util/Iterator;->hasNext()Z

    move-result v8

    if-eqz v8, :cond_3

    invoke-interface {v7}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v8

    check-cast v8, Landroid/content/pm/ResolveInfo;

    .line 291
    iget-object v9, v8, Landroid/content/pm/ResolveInfo;->activityInfo:Landroid/content/pm/ActivityInfo;

    if-eqz v9, :cond_0

    iget-object v9, v8, Landroid/content/pm/ResolveInfo;->activityInfo:Landroid/content/pm/ActivityInfo;

    iget-boolean v9, v9, Landroid/content/pm/ActivityInfo;->exported:Z

    if-nez v9, :cond_1

    goto :goto_0

    .line 292
    :cond_1
    iget-object v9, v8, Landroid/content/pm/ResolveInfo;->activityInfo:Landroid/content/pm/ActivityInfo;

    iget-object v9, v9, Landroid/content/pm/ActivityInfo;->packageName:Ljava/lang/String;

    .line 293
    new-instance v10, Landroid/content/Intent;

    invoke-direct {v10, v2}, Landroid/content/Intent;-><init>(Landroid/content/Intent;)V

    invoke-virtual {v10, v9}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;

    move-result-object v10

    .line 294
    invoke-virtual {v10, v3}, Landroid/content/Intent;->resolveActivity(Landroid/content/pm/PackageManager;)Landroid/content/ComponentName;

    move-result-object v10

    if-eqz v10, :cond_2

    .line 295
    iget-object v8, v8, Landroid/content/pm/ResolveInfo;->activityInfo:Landroid/content/pm/ActivityInfo;

    iget-object v8, v8, Landroid/content/pm/ActivityInfo;->applicationInfo:Landroid/content/pm/ApplicationInfo;

    invoke-virtual {v8, v3}, Landroid/content/pm/ApplicationInfo;->loadLabel(Landroid/content/pm/PackageManager;)Ljava/lang/CharSequence;

    move-result-object v8

    invoke-interface {v8}, Ljava/lang/CharSequence;->toString()Ljava/lang/String;

    move-result-object v8

    invoke-virtual {v5, v9, v8}, Ljava/util/LinkedHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 296
    :cond_2
    goto :goto_0

    .line 297
    :cond_3
    invoke-virtual {v5}, Ljava/util/LinkedHashMap;->isEmpty()Z

    move-result v7

    if-eqz v7, :cond_4

    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->saveChoice()V

    return-void

    .line 298
    :cond_4
    invoke-virtual {v3, v4, v6}, Landroid/content/pm/PackageManager;->resolveActivity(Landroid/content/Intent;I)Landroid/content/pm/ResolveInfo;

    move-result-object v3

    .line 299
    if-eqz v3, :cond_5

    iget-object v4, v3, Landroid/content/pm/ResolveInfo;->activityInfo:Landroid/content/pm/ActivityInfo;

    if-eqz v4, :cond_5

    iget-object v4, v3, Landroid/content/pm/ResolveInfo;->activityInfo:Landroid/content/pm/ActivityInfo;

    iget-object v4, v4, Landroid/content/pm/ActivityInfo;->packageName:Ljava/lang/String;

    invoke-virtual {v5, v4}, Ljava/util/LinkedHashMap;->containsKey(Ljava/lang/Object;)Z

    move-result v4

    if-eqz v4, :cond_5

    .line 300
    new-instance v1, Landroid/content/Intent;

    invoke-direct {v1, v2}, Landroid/content/Intent;-><init>(Landroid/content/Intent;)V

    iget-object v2, v3, Landroid/content/pm/ResolveInfo;->activityInfo:Landroid/content/pm/ActivityInfo;

    iget-object v2, v2, Landroid/content/pm/ActivityInfo;->packageName:Ljava/lang/String;

    invoke-virtual {v1, v2}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;

    move-result-object v1

    invoke-direct {p0, v1}, Lcom/exvius/local/BugReportActivity;->openEmail(Landroid/content/Intent;)V

    .line 301
    return-void

    .line 303
    :cond_5
    new-instance v3, Ljava/util/ArrayList;

    invoke-virtual {v5}, Ljava/util/LinkedHashMap;->keySet()Ljava/util/Set;

    move-result-object v4

    invoke-direct {v3, v4}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V

    .line 304
    invoke-virtual {v3}, Ljava/util/ArrayList;->size()I

    move-result v4

    if-ne v4, v1, :cond_6

    new-instance v1, Landroid/content/Intent;

    invoke-direct {v1, v2}, Landroid/content/Intent;-><init>(Landroid/content/Intent;)V

    invoke-virtual {v3, v0}, Ljava/util/ArrayList;->get(I)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/String;

    invoke-virtual {v1, v2}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;

    move-result-object v1

    invoke-direct {p0, v1}, Lcom/exvius/local/BugReportActivity;->openEmail(Landroid/content/Intent;)V

    return-void

    .line 305
    :cond_6
    new-instance v1, Landroid/app/AlertDialog$Builder;

    invoke-direct {v1, p0}, Landroid/app/AlertDialog$Builder;-><init>(Landroid/content/Context;)V

    const-string v4, "Choose email app"

    invoke-virtual {v1, v4}, Landroid/app/AlertDialog$Builder;->setTitle(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    .line 306
    invoke-virtual {v5}, Ljava/util/LinkedHashMap;->values()Ljava/util/Collection;

    move-result-object v4

    new-array v5, v0, [Ljava/lang/String;

    invoke-interface {v4, v5}, Ljava/util/Collection;->toArray([Ljava/lang/Object;)[Ljava/lang/Object;

    move-result-object v4

    check-cast v4, [Ljava/lang/CharSequence;

    new-instance v5, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda9;

    invoke-direct {v5, p0, v2, v3}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda9;-><init>(Lcom/exvius/local/BugReportActivity;Landroid/content/Intent;Ljava/util/ArrayList;)V

    invoke-virtual {v1, v4, v5}, Landroid/app/AlertDialog$Builder;->setItems([Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    const-string v2, "Cancel"

    new-instance v3, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda10;

    invoke-direct {v3, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda10;-><init>(Lcom/exvius/local/BugReportActivity;)V

    .line 308
    invoke-virtual {v1, v2, v3}, Landroid/app/AlertDialog$Builder;->setNegativeButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    new-instance v2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda11;

    invoke-direct {v2, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda11;-><init>(Lcom/exvius/local/BugReportActivity;)V

    .line 309
    invoke-virtual {v1, v2}, Landroid/app/AlertDialog$Builder;->setOnCancelListener(Landroid/content/DialogInterface$OnCancelListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v1

    invoke-virtual {v1}, Landroid/app/AlertDialog$Builder;->show()Landroid/app/AlertDialog;
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0

    .line 310
    goto :goto_1

    :catch_0
    move-exception v1

    iput-boolean v0, p0, Lcom/exvius/local/BugReportActivity;->emailOpened:Z

    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->saveChoice()V

    .line 311
    :goto_1
    return-void
.end method

.method private failed(Ljava/lang/String;)V
    .locals 2

    .line 346
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->isFinishing()Z

    move-result v0

    if-eqz v0, :cond_0

    return-void

    .line 347
    :cond_0
    new-instance v0, Landroid/app/AlertDialog$Builder;

    invoke-direct {v0, p0}, Landroid/app/AlertDialog$Builder;-><init>(Landroid/content/Context;)V

    const-string v1, "Bug Report"

    invoke-virtual {v0, v1}, Landroid/app/AlertDialog$Builder;->setTitle(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;

    move-result-object v0

    invoke-virtual {v0, p1}, Landroid/app/AlertDialog$Builder;->setMessage(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;

    move-result-object p1

    new-instance v0, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda17;

    invoke-direct {v0, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda17;-><init>(Lcom/exvius/local/BugReportActivity;)V

    .line 348
    const-string v1, "Close"

    invoke-virtual {p1, v1, v0}, Landroid/app/AlertDialog$Builder;->setPositiveButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;

    move-result-object p1

    new-instance v0, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda18;

    invoke-direct {v0, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda18;-><init>(Lcom/exvius/local/BugReportActivity;)V

    invoke-virtual {p1, v0}, Landroid/app/AlertDialog$Builder;->setOnCancelListener(Landroid/content/DialogInterface$OnCancelListener;)Landroid/app/AlertDialog$Builder;

    move-result-object p1

    invoke-virtual {p1}, Landroid/app/AlertDialog$Builder;->show()Landroid/app/AlertDialog;

    .line 349
    return-void
.end method

.method static synthetic lambda$launch$1(Landroid/app/Activity;Ljava/lang/String;)V
    .locals 2

    .line 58
    :try_start_0
    new-instance v0, Landroid/content/Intent;

    const-class v1, Lcom/exvius/local/BugReportActivity;

    invoke-direct {v0, p0, v1}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V

    .line 59
    if-eqz p1, :cond_0

    const-string v1, "com.exvius.local.ERROR_DESCRIPTION"

    invoke-virtual {v0, v1, p1}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;

    .line 60
    :cond_0
    invoke-virtual {p0, v0}, Landroid/app/Activity;->startActivity(Landroid/content/Intent;)V
    :try_end_0
    .catch Ljava/lang/RuntimeException; {:try_start_0 .. :try_end_0} :catch_0

    .line 62
    goto :goto_0

    :catch_0
    move-exception p1

    const-string p1, "Unable to open Bug Report"

    const/4 v0, 0x1

    invoke-static {p0, p1, v0}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object p0

    invoke-virtual {p0}, Landroid/widget/Toast;->show()V

    .line 63
    :goto_0
    return-void
.end method

.method static synthetic lambda$static$0(Ljava/lang/Runnable;)Ljava/lang/Thread;
    .locals 2

    .line 39
    new-instance v0, Ljava/lang/Thread;

    const-string v1, "Exvius report"

    invoke-direct {v0, p0, v1}, Ljava/lang/Thread;-><init>(Ljava/lang/Runnable;Ljava/lang/String;)V

    return-object v0
.end method

.method private static launch(Ljava/lang/String;)Z
    .locals 4

    .line 53
    const/4 v0, 0x0

    :try_start_0
    const-string v1, "org.cocos2dx.lib.Cocos2dxActivity"

    invoke-static {v1}, Ljava/lang/Class;->forName(Ljava/lang/String;)Ljava/lang/Class;

    move-result-object v1

    const-string v2, "getContext"

    new-array v3, v0, [Ljava/lang/Class;

    invoke-virtual {v1, v2, v3}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v1

    new-array v2, v0, [Ljava/lang/Object;

    const/4 v3, 0x0

    invoke-virtual {v1, v3, v2}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Landroid/content/Context;

    .line 54
    instance-of v2, v1, Landroid/app/Activity;

    if-nez v2, :cond_0

    return v0

    .line 55
    :cond_0
    check-cast v1, Landroid/app/Activity;

    .line 56
    new-instance v2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda0;

    invoke-direct {v2, v1, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda0;-><init>(Landroid/app/Activity;Ljava/lang/String;)V

    invoke-virtual {v1, v2}, Landroid/app/Activity;->runOnUiThread(Ljava/lang/Runnable;)V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0

    .line 64
    const/4 p0, 0x1

    return p0

    .line 65
    :catch_0
    move-exception p0

    return v0
.end method

.method private makeFfbeButton(Ljava/lang/String;IIII)Landroid/widget/Button;
    .locals 6

    .line 97
    new-instance v0, Landroid/widget/Button;

    invoke-direct {v0, p0}, Landroid/widget/Button;-><init>(Landroid/content/Context;)V

    .line 98
    invoke-virtual {v0, p1}, Landroid/widget/Button;->setText(Ljava/lang/CharSequence;)V

    .line 99
    const/4 p1, 0x0

    invoke-virtual {v0, p1}, Landroid/widget/Button;->setAllCaps(Z)V

    .line 100
    invoke-virtual {v0, p5}, Landroid/widget/Button;->setTextColor(I)V

    .line 101
    const/high16 p5, 0x41580000    # 13.5f

    const/4 v1, 0x2

    invoke-virtual {v0, v1, p5}, Landroid/widget/Button;->setTextSize(IF)V

    .line 102
    sget-object p5, Landroid/graphics/Typeface;->DEFAULT_BOLD:Landroid/graphics/Typeface;

    invoke-virtual {v0, p5}, Landroid/widget/Button;->setTypeface(Landroid/graphics/Typeface;)V

    .line 103
    const/16 p5, 0x8

    invoke-direct {p0, p5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v2

    invoke-direct {p0, p5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v3

    invoke-direct {p0, p5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v4

    invoke-direct {p0, p5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v5

    invoke-virtual {v0, v2, v3, v4, v5}, Landroid/widget/Button;->setPadding(IIII)V

    .line 104
    const/16 v2, 0x28

    invoke-direct {p0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v3

    invoke-virtual {v0, v3}, Landroid/widget/Button;->setMinimumHeight(I)V

    .line 105
    invoke-direct {p0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v2

    invoke-virtual {v0, v2}, Landroid/widget/Button;->setMinHeight(I)V

    .line 106
    new-instance v2, Landroid/graphics/drawable/GradientDrawable;

    sget-object v3, Landroid/graphics/drawable/GradientDrawable$Orientation;->TOP_BOTTOM:Landroid/graphics/drawable/GradientDrawable$Orientation;

    filled-new-array {p2, p3}, [I

    move-result-object p2

    invoke-direct {v2, v3, p2}, Landroid/graphics/drawable/GradientDrawable;-><init>(Landroid/graphics/drawable/GradientDrawable$Orientation;[I)V

    .line 107
    invoke-direct {p0, p5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result p2

    int-to-float p2, p2

    invoke-virtual {v2, p2}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 108
    invoke-direct {p0, v1}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result p2

    invoke-virtual {v2, p2, p4}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 109
    invoke-virtual {v0, v2}, Landroid/widget/Button;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 110
    new-instance p2, Landroid/widget/LinearLayout$LayoutParams;

    const/4 p3, -0x2

    const/high16 p4, 0x3f800000    # 1.0f

    invoke-direct {p2, p1, p3, p4}, Landroid/widget/LinearLayout$LayoutParams;-><init>(IIF)V

    .line 111
    const/4 p3, 0x4

    invoke-direct {p0, p3}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result p4

    invoke-direct {p0, p3}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result p3

    invoke-virtual {p2, p4, p1, p3, p1}, Landroid/widget/LinearLayout$LayoutParams;->setMargins(IIII)V

    .line 112
    invoke-virtual {v0, p2}, Landroid/widget/Button;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 113
    return-object v0
.end method

.method public static openBugReport()Z
    .locals 1

    .line 44
    const/4 v0, 0x0

    invoke-static {v0}, Lcom/exvius/local/BugReportActivity;->launch(Ljava/lang/String;)Z

    move-result v0

    return v0
.end method

.method public static openBugReportForError(Ljava/lang/String;)Z
    .locals 0

    .line 48
    invoke-static {p0}, Lcom/exvius/local/BugReportActivity;->launch(Ljava/lang/String;)Z

    move-result p0

    return p0
.end method

.method private openEmail(Landroid/content/Intent;)V
    .locals 1

    .line 313
    const/4 v0, 0x1

    :try_start_0
    iput-boolean v0, p0, Lcom/exvius/local/BugReportActivity;->emailOpened:Z

    invoke-virtual {p0, p1}, Lcom/exvius/local/BugReportActivity;->startActivity(Landroid/content/Intent;)V
    :try_end_0
    .catch Ljava/lang/RuntimeException; {:try_start_0 .. :try_end_0} :catch_0

    .line 314
    goto :goto_0

    :catch_0
    move-exception p1

    const/4 p1, 0x0

    iput-boolean p1, p0, Lcom/exvius/local/BugReportActivity;->emailOpened:Z

    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->saveChoice()V

    .line 315
    :goto_0
    return-void
.end method

.method private prepare(Ljava/lang/String;)V
    .locals 1

    .line 249
    const/4 v0, 0x0

    invoke-direct {p0, p1, v0}, Lcom/exvius/local/BugReportActivity;->prepare(Ljava/lang/String;Z)V

    .line 250
    return-void
.end method

.method private prepare(Ljava/lang/String;Z)V
    .locals 3

    .line 253
    const-string v0, "Preparing report..."

    const/4 v1, 0x0

    invoke-static {p0, v0, v1}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object v0

    invoke-virtual {v0}, Landroid/widget/Toast;->show()V

    .line 254
    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->activeCampaign()Ljava/io/File;

    move-result-object v0

    .line 255
    sget-object v1, Lcom/exvius/local/BugReportActivity;->worker:Ljava/util/concurrent/ExecutorService;

    new-instance v2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda19;

    invoke-direct {v2, p0, p2, p1, v0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda19;-><init>(Lcom/exvius/local/BugReportActivity;ZLjava/lang/String;Ljava/io/File;)V

    invoke-interface {v1, v2}, Ljava/util/concurrent/ExecutorService;->execute(Ljava/lang/Runnable;)V

    .line 269
    return-void
.end method

.method private save()V
    .locals 3

    .line 325
    :try_start_0
    new-instance v0, Landroid/content/Intent;

    const-string v1, "android.intent.action.CREATE_DOCUMENT"

    invoke-direct {v0, v1}, Landroid/content/Intent;-><init>(Ljava/lang/String;)V

    const-string v1, "application/zip"

    invoke-virtual {v0, v1}, Landroid/content/Intent;->setType(Ljava/lang/String;)Landroid/content/Intent;

    move-result-object v0

    const-string v1, "android.intent.category.OPENABLE"

    .line 326
    invoke-virtual {v0, v1}, Landroid/content/Intent;->addCategory(Ljava/lang/String;)Landroid/content/Intent;

    move-result-object v0

    const-string v1, "android.intent.extra.TITLE"

    invoke-static {}, Lio/github/sinzero311/ultimate/BugReportName;->name()Ljava/lang/String;

    move-result-object v2

    invoke-virtual {v0, v1, v2}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;

    move-result-object v0

    .line 327
    const/16 v1, 0x2cf

    invoke-virtual {p0, v0, v1}, Lcom/exvius/local/BugReportActivity;->startActivityForResult(Landroid/content/Intent;I)V
    :try_end_0
    .catch Ljava/lang/RuntimeException; {:try_start_0 .. :try_end_0} :catch_0

    .line 328
    goto :goto_0

    :catch_0
    move-exception v0

    const-string v0, "The document picker is unavailable. The report is retained for another attempt."

    invoke-direct {p0, v0}, Lcom/exvius/local/BugReportActivity;->failed(Ljava/lang/String;)V

    .line 329
    :goto_0
    return-void
.end method

.method private saveChoice()V
    .locals 3

    .line 317
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->isFinishing()Z

    move-result v0

    if-eqz v0, :cond_0

    return-void

    .line 318
    :cond_0
    new-instance v0, Landroid/app/AlertDialog$Builder;

    invoke-direct {v0, p0}, Landroid/app/AlertDialog$Builder;-><init>(Landroid/content/Context;)V

    const-string v1, "Report ready"

    invoke-virtual {v0, v1}, Landroid/app/AlertDialog$Builder;->setTitle(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;

    move-result-object v0

    .line 319
    const-string v1, "You can save the ZIP and send it to ffbeoffline@proton.me later."

    invoke-virtual {v0, v1}, Landroid/app/AlertDialog$Builder;->setMessage(Ljava/lang/CharSequence;)Landroid/app/AlertDialog$Builder;

    move-result-object v0

    new-instance v1, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda1;

    invoke-direct {v1, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda1;-><init>(Lcom/exvius/local/BugReportActivity;)V

    .line 320
    const-string v2, "Save Report"

    invoke-virtual {v0, v2, v1}, Landroid/app/AlertDialog$Builder;->setPositiveButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v0

    new-instance v1, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda2;

    invoke-direct {v1, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda2;-><init>(Lcom/exvius/local/BugReportActivity;)V

    .line 321
    const-string v2, "Close"

    invoke-virtual {v0, v2, v1}, Landroid/app/AlertDialog$Builder;->setNegativeButton(Ljava/lang/CharSequence;Landroid/content/DialogInterface$OnClickListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v0

    new-instance v1, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda3;

    invoke-direct {v1, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda3;-><init>(Lcom/exvius/local/BugReportActivity;)V

    invoke-virtual {v0, v1}, Landroid/app/AlertDialog$Builder;->setOnCancelListener(Landroid/content/DialogInterface$OnCancelListener;)Landroid/app/AlertDialog$Builder;

    move-result-object v0

    invoke-virtual {v0}, Landroid/app/AlertDialog$Builder;->show()Landroid/app/AlertDialog;

    .line 322
    return-void
.end method

.method private showStyledBugReportDialog()V
    .locals 16

    .line 117
    move-object/from16 v0, p0

    new-instance v6, Landroid/app/Dialog;

    invoke-direct {v6, v0}, Landroid/app/Dialog;-><init>(Landroid/content/Context;)V

    .line 118
    const/4 v1, 0x1

    invoke-virtual {v6, v1}, Landroid/app/Dialog;->requestWindowFeature(I)Z

    .line 119
    invoke-virtual {v6}, Landroid/app/Dialog;->getWindow()Landroid/view/Window;

    move-result-object v2

    const/4 v3, 0x0

    if-eqz v2, :cond_0

    .line 120
    invoke-virtual {v6}, Landroid/app/Dialog;->getWindow()Landroid/view/Window;

    move-result-object v2

    new-instance v4, Landroid/graphics/drawable/ColorDrawable;

    invoke-direct {v4, v3}, Landroid/graphics/drawable/ColorDrawable;-><init>(I)V

    invoke-virtual {v2, v4}, Landroid/view/Window;->setBackgroundDrawable(Landroid/graphics/drawable/Drawable;)V

    .line 124
    :cond_0
    new-instance v7, Landroid/widget/FrameLayout;

    invoke-direct {v7, v0}, Landroid/widget/FrameLayout;-><init>(Landroid/content/Context;)V

    .line 125
    const/16 v2, 0xa

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v4

    const/16 v5, 0xe

    invoke-direct {v0, v5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v8

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v9

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v10

    invoke-virtual {v7, v4, v8, v9, v10}, Landroid/widget/FrameLayout;->setPadding(IIII)V

    .line 128
    new-instance v8, Landroid/widget/LinearLayout;

    invoke-direct {v8, v0}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 129
    invoke-virtual {v8, v1}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 130
    new-instance v4, Landroid/graphics/drawable/GradientDrawable;

    sget-object v9, Landroid/graphics/drawable/GradientDrawable$Orientation;->TOP_BOTTOM:Landroid/graphics/drawable/GradientDrawable$Orientation;

    const v10, -0xfcebd0

    const v11, -0xfdf2de

    const v12, -0xf7d7aa

    filled-new-array {v12, v10, v11}, [I

    move-result-object v10

    invoke-direct {v4, v9, v10}, Landroid/graphics/drawable/GradientDrawable;-><init>(Landroid/graphics/drawable/GradientDrawable$Orientation;[I)V

    .line 133
    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v9

    int-to-float v9, v9

    invoke-virtual {v4, v9}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 134
    const/4 v9, 0x2

    invoke-direct {v0, v9}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v10

    const v11, -0xb07d3e

    invoke-virtual {v4, v10, v11}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 135
    invoke-virtual {v8, v4}, Landroid/widget/LinearLayout;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 136
    const/16 v4, 0x10

    invoke-direct {v0, v4}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v10

    const/16 v11, 0x1c

    invoke-direct {v0, v11}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v12

    invoke-direct {v0, v4}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v13

    invoke-direct {v0, v5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v14

    invoke-virtual {v8, v10, v12, v13, v14}, Landroid/widget/LinearLayout;->setPadding(IIII)V

    .line 137
    new-instance v10, Landroid/widget/FrameLayout$LayoutParams;

    const/4 v12, -0x1

    const/4 v13, -0x2

    invoke-direct {v10, v12, v13}, Landroid/widget/FrameLayout$LayoutParams;-><init>(II)V

    .line 139
    const/16 v14, 0xc

    invoke-direct {v0, v14}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v14

    iput v14, v10, Landroid/widget/FrameLayout$LayoutParams;->topMargin:I

    .line 140
    invoke-virtual {v8, v10}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 143
    new-instance v10, Landroid/widget/TextView;

    invoke-direct {v10, v0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 144
    const-string v14, "Reports include your description, recent logs, device details, and your campaign save when available. Send Report opens your email app. Save Log ZIP saves directly. Every report is made fresh, with the newest logs."

    invoke-virtual {v10, v14}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 145
    const v14, -0x190f01

    invoke-virtual {v10, v14}, Landroid/widget/TextView;->setTextColor(I)V

    .line 146
    const/high16 v14, 0x41580000    # 13.5f

    invoke-virtual {v10, v9, v14}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 147
    invoke-direct {v0, v9}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v15

    int-to-float v15, v15

    const/high16 v11, 0x3f800000    # 1.0f

    invoke-virtual {v10, v15, v11}, Landroid/widget/TextView;->setLineSpacing(FF)V

    .line 148
    invoke-virtual {v8, v10}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 151
    new-instance v10, Landroid/widget/LinearLayout;

    invoke-direct {v10, v0}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 152
    invoke-virtual {v10, v3}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 153
    invoke-virtual {v10, v4}, Landroid/widget/LinearLayout;->setGravity(I)V

    .line 154
    new-instance v4, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v4, v12, v13}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 155
    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v15

    iput v15, v4, Landroid/widget/LinearLayout$LayoutParams;->topMargin:I

    .line 156
    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v15

    iput v15, v4, Landroid/widget/LinearLayout$LayoutParams;->bottomMargin:I

    .line 157
    invoke-virtual {v10, v4}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 158
    new-instance v4, Landroid/view/View;

    invoke-direct {v4, v0}, Landroid/view/View;-><init>(Landroid/content/Context;)V

    .line 159
    new-instance v15, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v0, v1}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v5

    invoke-direct {v15, v3, v5, v11}, Landroid/widget/LinearLayout$LayoutParams;-><init>(IIF)V

    invoke-virtual {v4, v15}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 160
    new-instance v5, Landroid/graphics/drawable/GradientDrawable;

    sget-object v15, Landroid/graphics/drawable/GradientDrawable$Orientation;->LEFT_RIGHT:Landroid/graphics/drawable/GradientDrawable$Orientation;

    const v2, 0x49b8f5

    const v12, -0xb6470b

    filled-new-array {v2, v12}, [I

    move-result-object v13

    invoke-direct {v5, v15, v13}, Landroid/graphics/drawable/GradientDrawable;-><init>(Landroid/graphics/drawable/GradientDrawable$Orientation;[I)V

    invoke-virtual {v4, v5}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 161
    new-instance v5, Landroid/widget/TextView;

    invoke-direct {v5, v0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 162
    const-string v13, " \u25c6 "

    invoke-virtual {v5, v13}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 163
    const v13, -0x962d01

    invoke-virtual {v5, v13}, Landroid/widget/TextView;->setTextColor(I)V

    .line 164
    const/high16 v13, 0x41200000    # 10.0f

    invoke-virtual {v5, v9, v13}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 165
    new-instance v13, Landroid/view/View;

    invoke-direct {v13, v0}, Landroid/view/View;-><init>(Landroid/content/Context;)V

    .line 166
    new-instance v15, Landroid/widget/LinearLayout$LayoutParams;

    invoke-direct {v0, v1}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v9

    invoke-direct {v15, v3, v9, v11}, Landroid/widget/LinearLayout$LayoutParams;-><init>(IIF)V

    invoke-virtual {v13, v15}, Landroid/view/View;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 167
    new-instance v9, Landroid/graphics/drawable/GradientDrawable;

    sget-object v11, Landroid/graphics/drawable/GradientDrawable$Orientation;->LEFT_RIGHT:Landroid/graphics/drawable/GradientDrawable$Orientation;

    filled-new-array {v12, v2}, [I

    move-result-object v2

    invoke-direct {v9, v11, v2}, Landroid/graphics/drawable/GradientDrawable;-><init>(Landroid/graphics/drawable/GradientDrawable$Orientation;[I)V

    invoke-virtual {v13, v9}, Landroid/view/View;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 168
    invoke-virtual {v10, v4}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 169
    invoke-virtual {v10, v5}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 170
    invoke-virtual {v10, v13}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 171
    invoke-virtual {v8, v10}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 174
    new-instance v2, Landroid/widget/TextView;

    invoke-direct {v2, v0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 175
    const-string v4, "What went wrong? Tell us what you were doing, what happened, and what you expected instead."

    invoke-virtual {v2, v4}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 176
    const v4, -0x271701

    invoke-virtual {v2, v4}, Landroid/widget/TextView;->setTextColor(I)V

    .line 177
    const/4 v4, 0x2

    invoke-virtual {v2, v4, v14}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 178
    new-instance v4, Landroid/widget/LinearLayout$LayoutParams;

    const/4 v5, -0x2

    const/4 v9, -0x1

    invoke-direct {v4, v9, v5}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 179
    const/16 v5, 0x8

    invoke-direct {v0, v5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v9

    iput v9, v4, Landroid/widget/LinearLayout$LayoutParams;->bottomMargin:I

    .line 180
    invoke-virtual {v2, v4}, Landroid/widget/TextView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 181
    invoke-virtual {v8, v2}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 184
    new-instance v9, Landroid/widget/EditText;

    invoke-direct {v9, v0}, Landroid/widget/EditText;-><init>(Landroid/content/Context;)V

    .line 185
    const-string v2, "Describe the issue..."

    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setHint(Ljava/lang/CharSequence;)V

    .line 186
    const v2, -0xa27f52

    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setHintTextColor(I)V

    .line 187
    const/4 v2, -0x1

    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setTextColor(I)V

    .line 188
    const/high16 v2, 0x41600000    # 14.0f

    const/4 v4, 0x2

    invoke-virtual {v9, v4, v2}, Landroid/widget/EditText;->setTextSize(IF)V

    .line 189
    const v2, 0x800033

    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setGravity(I)V

    .line 190
    const/4 v2, 0x4

    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setMinLines(I)V

    .line 191
    invoke-virtual {v9, v5}, Landroid/widget/EditText;->setMaxLines(I)V

    .line 192
    const v2, 0x20001

    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setInputType(I)V

    .line 193
    new-array v2, v1, [Landroid/text/InputFilter;

    new-instance v4, Landroid/text/InputFilter$LengthFilter;

    const/16 v10, 0xfa0

    invoke-direct {v4, v10}, Landroid/text/InputFilter$LengthFilter;-><init>(I)V

    aput-object v4, v2, v3

    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setFilters([Landroid/text/InputFilter;)V

    .line 194
    const/16 v2, 0xa

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v4

    invoke-direct {v0, v5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v10

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v2

    invoke-direct {v0, v5}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v5

    invoke-virtual {v9, v4, v10, v2, v5}, Landroid/widget/EditText;->setPadding(IIII)V

    .line 195
    new-instance v2, Landroid/graphics/drawable/GradientDrawable;

    invoke-direct {v2}, Landroid/graphics/drawable/GradientDrawable;-><init>()V

    .line 196
    const v4, -0xfbebd5

    invoke-virtual {v2, v4}, Landroid/graphics/drawable/GradientDrawable;->setColor(I)V

    .line 197
    const/4 v10, 0x6

    invoke-direct {v0, v10}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v4

    int-to-float v4, v4

    invoke-virtual {v2, v4}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 198
    invoke-direct {v0, v1}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v1

    const v4, -0xcc985d

    invoke-virtual {v2, v1, v4}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 199
    invoke-virtual {v9, v2}, Landroid/widget/EditText;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 200
    new-instance v1, Landroid/widget/LinearLayout$LayoutParams;

    const/4 v2, -0x1

    const/4 v5, -0x2

    invoke-direct {v1, v2, v5}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 201
    const/16 v2, 0xe

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v2

    iput v2, v1, Landroid/widget/LinearLayout$LayoutParams;->bottomMargin:I

    .line 202
    invoke-virtual {v9, v1}, Landroid/widget/EditText;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 203
    invoke-virtual {v8, v9}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 206
    new-instance v11, Landroid/widget/LinearLayout;

    invoke-direct {v11, v0}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    .line 207
    invoke-virtual {v11, v3}, Landroid/widget/LinearLayout;->setOrientation(I)V

    .line 208
    const/16 v12, 0x11

    invoke-virtual {v11, v12}, Landroid/widget/LinearLayout;->setGravity(I)V

    .line 209
    const v4, -0xb56d24

    const/4 v5, -0x1

    const-string v1, "Save Log ZIP"

    const v2, -0xebaf60

    const v3, -0xf7d7a8

    invoke-direct/range {v0 .. v5}, Lcom/exvius/local/BugReportActivity;->makeFfbeButton(Ljava/lang/String;IIII)Landroid/widget/Button;

    move-result-object v13

    .line 210
    const v4, -0xc5a378

    const v5, -0x1f1301

    const-string v1, "Cancel"

    const v2, -0xeacfac

    const v3, -0xf6e7d0

    move-object/from16 v0, p0

    invoke-direct/range {v0 .. v5}, Lcom/exvius/local/BugReportActivity;->makeFfbeButton(Ljava/lang/String;IIII)Landroid/widget/Button;

    move-result-object v14

    .line 211
    const v4, -0x851701

    const/4 v5, -0x1

    const-string v1, "Send Report"

    const v2, -0xd74b08

    const v3, -0xf3a748

    invoke-direct/range {v0 .. v5}, Lcom/exvius/local/BugReportActivity;->makeFfbeButton(Ljava/lang/String;IIII)Landroid/widget/Button;

    move-result-object v1

    .line 212
    new-instance v2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda12;

    invoke-direct {v2, v0, v6, v9}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda12;-><init>(Lcom/exvius/local/BugReportActivity;Landroid/app/Dialog;Landroid/widget/EditText;)V

    invoke-virtual {v13, v2}, Landroid/widget/Button;->setOnClickListener(Landroid/view/View$OnClickListener;)V

    .line 213
    new-instance v2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda13;

    invoke-direct {v2, v0, v6}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda13;-><init>(Lcom/exvius/local/BugReportActivity;Landroid/app/Dialog;)V

    invoke-virtual {v14, v2}, Landroid/widget/Button;->setOnClickListener(Landroid/view/View$OnClickListener;)V

    .line 214
    new-instance v2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda14;

    invoke-direct {v2, v0, v6, v9}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda14;-><init>(Lcom/exvius/local/BugReportActivity;Landroid/app/Dialog;Landroid/widget/EditText;)V

    invoke-virtual {v1, v2}, Landroid/widget/Button;->setOnClickListener(Landroid/view/View$OnClickListener;)V

    .line 215
    invoke-virtual {v11, v13}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 216
    invoke-virtual {v11, v14}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 217
    invoke-virtual {v11, v1}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 218
    invoke-virtual {v8, v11}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 220
    invoke-virtual {v7, v8}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;)V

    .line 223
    new-instance v1, Landroid/widget/TextView;

    invoke-direct {v1, v0}, Landroid/widget/TextView;-><init>(Landroid/content/Context;)V

    .line 224
    const-string v2, "Bug Report"

    invoke-virtual {v1, v2}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    .line 225
    const/4 v2, -0x1

    invoke-virtual {v1, v2}, Landroid/widget/TextView;->setTextColor(I)V

    .line 226
    const/high16 v2, 0x41800000    # 16.0f

    const/4 v4, 0x2

    invoke-virtual {v1, v4, v2}, Landroid/widget/TextView;->setTextSize(IF)V

    .line 227
    sget-object v2, Landroid/graphics/Typeface;->DEFAULT_BOLD:Landroid/graphics/Typeface;

    invoke-virtual {v1, v2}, Landroid/widget/TextView;->setTypeface(Landroid/graphics/Typeface;)V

    .line 228
    invoke-virtual {v1, v12}, Landroid/widget/TextView;->setGravity(I)V

    .line 229
    const/16 v2, 0x1c

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v3

    const/4 v4, 0x5

    invoke-direct {v0, v4}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v5

    invoke-direct {v0, v2}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v2

    invoke-direct {v0, v4}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v4

    invoke-virtual {v1, v3, v5, v2, v4}, Landroid/widget/TextView;->setPadding(IIII)V

    .line 230
    new-instance v2, Landroid/graphics/drawable/GradientDrawable;

    sget-object v3, Landroid/graphics/drawable/GradientDrawable$Orientation;->TOP_BOTTOM:Landroid/graphics/drawable/GradientDrawable$Orientation;

    const v4, -0xe6a750

    const v5, -0xf7dcae

    filled-new-array {v4, v5}, [I

    move-result-object v4

    invoke-direct {v2, v3, v4}, Landroid/graphics/drawable/GradientDrawable;-><init>(Landroid/graphics/drawable/GradientDrawable$Orientation;[I)V

    .line 233
    invoke-direct {v0, v10}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v3

    int-to-float v3, v3

    invoke-virtual {v2, v3}, Landroid/graphics/drawable/GradientDrawable;->setCornerRadius(F)V

    .line 234
    const/4 v4, 0x2

    invoke-direct {v0, v4}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v3

    const v4, -0x913701

    invoke-virtual {v2, v3, v4}, Landroid/graphics/drawable/GradientDrawable;->setStroke(II)V

    .line 235
    invoke-virtual {v1, v2}, Landroid/widget/TextView;->setBackground(Landroid/graphics/drawable/Drawable;)V

    .line 236
    new-instance v2, Landroid/widget/FrameLayout$LayoutParams;

    const/16 v3, 0xd2

    invoke-direct {v0, v3}, Lcom/exvius/local/BugReportActivity;->dp(I)I

    move-result v3

    const/16 v4, 0x31

    const/4 v5, -0x2

    invoke-direct {v2, v3, v5, v4}, Landroid/widget/FrameLayout$LayoutParams;-><init>(III)V

    .line 237
    invoke-virtual {v1, v2}, Landroid/widget/TextView;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 238
    invoke-virtual {v7, v1}, Landroid/widget/FrameLayout;->addView(Landroid/view/View;)V

    .line 240
    invoke-virtual {v6, v7}, Landroid/app/Dialog;->setContentView(Landroid/view/View;)V

    .line 241
    invoke-virtual {v6}, Landroid/app/Dialog;->getWindow()Landroid/view/Window;

    move-result-object v1

    if-eqz v1, :cond_1

    .line 242
    invoke-virtual {v0}, Lcom/exvius/local/BugReportActivity;->getResources()Landroid/content/res/Resources;

    move-result-object v1

    invoke-virtual {v1}, Landroid/content/res/Resources;->getDisplayMetrics()Landroid/util/DisplayMetrics;

    move-result-object v1

    iget v1, v1, Landroid/util/DisplayMetrics;->widthPixels:I

    int-to-float v1, v1

    const v2, 0x3f70a3d7    # 0.94f

    mul-float/2addr v1, v2

    float-to-int v1, v1

    .line 243
    invoke-virtual {v6}, Landroid/app/Dialog;->getWindow()Landroid/view/Window;

    move-result-object v2

    const/4 v5, -0x2

    invoke-virtual {v2, v1, v5}, Landroid/view/Window;->setLayout(II)V

    .line 245
    :cond_1
    new-instance v1, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda15;

    invoke-direct {v1, v0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda15;-><init>(Lcom/exvius/local/BugReportActivity;)V

    invoke-virtual {v6, v1}, Landroid/app/Dialog;->setOnCancelListener(Landroid/content/DialogInterface$OnCancelListener;)V

    .line 246
    invoke-virtual {v6}, Landroid/app/Dialog;->show()V

    .line 247
    return-void
.end method


# virtual methods
.method synthetic lambda$email$10$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;I)V
    .locals 0

    .line 308
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$email$11$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;)V
    .locals 0

    .line 309
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$email$9$com-exvius-local-BugReportActivity(Landroid/content/Intent;Ljava/util/ArrayList;Landroid/content/DialogInterface;I)V
    .locals 0

    .line 307
    new-instance p3, Landroid/content/Intent;

    invoke-direct {p3, p1}, Landroid/content/Intent;-><init>(Landroid/content/Intent;)V

    invoke-virtual {p2, p4}, Ljava/util/ArrayList;->get(I)Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Ljava/lang/String;

    invoke-virtual {p3, p1}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;

    move-result-object p1

    invoke-direct {p0, p1}, Lcom/exvius/local/BugReportActivity;->openEmail(Landroid/content/Intent;)V

    return-void
.end method

.method synthetic lambda$failed$18$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;I)V
    .locals 0

    .line 348
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$failed$19$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;)V
    .locals 0

    .line 348
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$onActivityResult$15$com-exvius-local-BugReportActivity()V
    .locals 2

    .line 341
    const-string v0, "Report saved"

    const/4 v1, 0x1

    invoke-static {p0, v0, v1}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object v0

    invoke-virtual {v0}, Landroid/widget/Toast;->show()V

    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$onActivityResult$16$com-exvius-local-BugReportActivity()V
    .locals 1

    .line 342
    const-string v0, "Unable to save. The report is retained for another attempt."

    invoke-direct {p0, v0}, Lcom/exvius/local/BugReportActivity;->failed(Ljava/lang/String;)V

    return-void
.end method

.method synthetic lambda$onActivityResult$17$com-exvius-local-BugReportActivity(Ljava/io/File;Landroid/net/Uri;)V
    .locals 3

    .line 337
    :try_start_0
    new-instance v0, Ljava/io/FileInputStream;

    invoke-direct {v0, p1}, Ljava/io/FileInputStream;-><init>(Ljava/io/File;)V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0

    :try_start_1
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object p1

    invoke-virtual {p1, p2}, Landroid/content/ContentResolver;->openOutputStream(Landroid/net/Uri;)Ljava/io/OutputStream;

    move-result-object p1
    :try_end_1
    .catchall {:try_start_1 .. :try_end_1} :catchall_2

    .line 338
    if-eqz p1, :cond_2

    .line 339
    const/16 p2, 0x2000

    :try_start_2
    new-array p2, p2, [B

    .line 340
    :goto_0
    invoke-virtual {v0, p2}, Ljava/io/InputStream;->read([B)I

    move-result v1

    const/4 v2, -0x1

    if-eq v1, v2, :cond_0

    const/4 v2, 0x0

    invoke-virtual {p1, p2, v2, v1}, Ljava/io/OutputStream;->write([BII)V

    goto :goto_0

    .line 341
    :cond_0
    new-instance p2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda4;

    invoke-direct {p2, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda4;-><init>(Lcom/exvius/local/BugReportActivity;)V

    invoke-virtual {p0, p2}, Lcom/exvius/local/BugReportActivity;->runOnUiThread(Ljava/lang/Runnable;)V
    :try_end_2
    .catchall {:try_start_2 .. :try_end_2} :catchall_0

    .line 342
    if-eqz p1, :cond_1

    :try_start_3
    invoke-virtual {p1}, Ljava/io/OutputStream;->close()V
    :try_end_3
    .catchall {:try_start_3 .. :try_end_3} :catchall_2

    :cond_1
    :try_start_4
    invoke-virtual {v0}, Ljava/io/InputStream;->close()V
    :try_end_4
    .catch Ljava/lang/Exception; {:try_start_4 .. :try_end_4} :catch_0

    goto :goto_4

    .line 337
    :catchall_0
    move-exception p2

    goto :goto_1

    .line 338
    :cond_2
    :try_start_5
    new-instance p2, Ljava/io/IOException;

    const-string v1, "Destination unavailable"

    invoke-direct {p2, v1}, Ljava/io/IOException;-><init>(Ljava/lang/String;)V

    throw p2
    :try_end_5
    .catchall {:try_start_5 .. :try_end_5} :catchall_0

    .line 337
    :goto_1
    if-eqz p1, :cond_3

    :try_start_6
    invoke-virtual {p1}, Ljava/io/OutputStream;->close()V
    :try_end_6
    .catchall {:try_start_6 .. :try_end_6} :catchall_1

    goto :goto_2

    :catchall_1
    move-exception p1

    :try_start_7
    invoke-virtual {p2, p1}, Ljava/lang/Throwable;->addSuppressed(Ljava/lang/Throwable;)V

    :cond_3
    :goto_2
    throw p2
    :try_end_7
    .catchall {:try_start_7 .. :try_end_7} :catchall_2

    :catchall_2
    move-exception p1

    :try_start_8
    invoke-virtual {v0}, Ljava/io/InputStream;->close()V
    :try_end_8
    .catchall {:try_start_8 .. :try_end_8} :catchall_3

    goto :goto_3

    :catchall_3
    move-exception p2

    :try_start_9
    invoke-virtual {p1, p2}, Ljava/lang/Throwable;->addSuppressed(Ljava/lang/Throwable;)V

    :goto_3
    throw p1
    :try_end_9
    .catch Ljava/lang/Exception; {:try_start_9 .. :try_end_9} :catch_0

    .line 342
    :catch_0
    move-exception p1

    new-instance p1, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda5;

    invoke-direct {p1, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda5;-><init>(Lcom/exvius/local/BugReportActivity;)V

    invoke-virtual {p0, p1}, Lcom/exvius/local/BugReportActivity;->runOnUiThread(Ljava/lang/Runnable;)V

    .line 343
    :goto_4
    return-void
.end method

.method synthetic lambda$prepare$6$com-exvius-local-BugReportActivity(Ljava/io/File;Z)V
    .locals 1

    .line 262
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->isFinishing()Z

    move-result v0

    if-nez v0, :cond_2

    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->isDestroyed()Z

    move-result v0

    if-eqz v0, :cond_0

    goto :goto_1

    .line 263
    :cond_0
    iput-object p1, p0, Lcom/exvius/local/BugReportActivity;->report:Ljava/io/File;

    .line 264
    if-eqz p2, :cond_1

    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->save()V

    goto :goto_0

    .line 265
    :cond_1
    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->email()V

    .line 266
    :goto_0
    return-void

    .line 262
    :cond_2
    :goto_1
    return-void
.end method

.method synthetic lambda$prepare$7$com-exvius-local-BugReportActivity()V
    .locals 1

    .line 267
    const-string v0, "Unable to prepare report. Game data has not changed."

    invoke-direct {p0, v0}, Lcom/exvius/local/BugReportActivity;->failed(Ljava/lang/String;)V

    return-void
.end method

.method synthetic lambda$prepare$8$com-exvius-local-BugReportActivity(ZLjava/lang/String;Ljava/io/File;)V
    .locals 7

    .line 257
    goto :cond_0   # u16: always build a FRESH report (blank description used to re-save the last zip)

    :try_start_0
    invoke-virtual {p2}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/String;->isEmpty()Z

    move-result v0

    if-eqz v0, :cond_0

    invoke-static {p0}, Lcom/exvius/local/Diagnostics;->reports(Landroid/content/Context;)Ljava/io/File;

    move-result-object v0

    invoke-static {v0}, Lcom/exvius/local/DiagnosticFiles;->latest(Ljava/io/File;)Ljava/io/File;

    move-result-object v0

    goto :goto_0

    .line 267
    :catch_0
    move-exception v0

    goto :goto_2

    .line 257
    :cond_0
    const/4 v0, 0x0

    .line 258
    :goto_0
    if-eqz v0, :cond_1

    goto :goto_1

    .line 259
    :cond_1
    invoke-static {p0}, Lcom/exvius/local/Diagnostics;->directory(Landroid/content/Context;)Ljava/io/File;

    move-result-object v1

    invoke-static {p0}, Lcom/exvius/local/Diagnostics;->reports(Landroid/content/Context;)Ljava/io/File;

    move-result-object v2

    .line 260
    invoke-static {p0}, Lcom/exvius/local/Diagnostics;->metadata(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v4

    invoke-static {p0}, Lcom/exvius/local/Diagnostics;->exits(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v5

    .line 259
    move-object v3, p2

    move-object v6, p3

    invoke-static/range {v1 .. v6}, Lcom/exvius/local/DiagnosticFiles;->report(Ljava/io/File;Ljava/io/File;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/io/File;)Ljava/io/File;

    move-result-object v0

    .line 261
    :goto_1
    new-instance p2, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda6;

    invoke-direct {p2, p0, v0, p1}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda6;-><init>(Lcom/exvius/local/BugReportActivity;Ljava/io/File;Z)V

    invoke-virtual {p0, p2}, Lcom/exvius/local/BugReportActivity;->runOnUiThread(Ljava/lang/Runnable;)V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0

    .line 267
    goto :goto_3

    :goto_2
    new-instance p1, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda7;

    invoke-direct {p1, p0}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda7;-><init>(Lcom/exvius/local/BugReportActivity;)V

    invoke-virtual {p0, p1}, Lcom/exvius/local/BugReportActivity;->runOnUiThread(Ljava/lang/Runnable;)V

    .line 268
    :goto_3
    return-void
.end method

.method synthetic lambda$saveChoice$12$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;I)V
    .locals 0

    .line 320
    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->save()V

    return-void
.end method

.method synthetic lambda$saveChoice$13$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;I)V
    .locals 0

    .line 321
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$saveChoice$14$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;)V
    .locals 0

    .line 321
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$showStyledBugReportDialog$2$com-exvius-local-BugReportActivity(Landroid/app/Dialog;Landroid/widget/EditText;Landroid/view/View;)V
    .locals 0

    .line 212
    invoke-virtual {p1}, Landroid/app/Dialog;->dismiss()V

    invoke-virtual {p2}, Landroid/widget/EditText;->getText()Landroid/text/Editable;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p1

    const/4 p2, 0x1

    invoke-direct {p0, p1, p2}, Lcom/exvius/local/BugReportActivity;->prepare(Ljava/lang/String;Z)V

    return-void
.end method

.method synthetic lambda$showStyledBugReportDialog$3$com-exvius-local-BugReportActivity(Landroid/app/Dialog;Landroid/view/View;)V
    .locals 0

    .line 213
    invoke-virtual {p1}, Landroid/app/Dialog;->dismiss()V

    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method synthetic lambda$showStyledBugReportDialog$4$com-exvius-local-BugReportActivity(Landroid/app/Dialog;Landroid/widget/EditText;Landroid/view/View;)V
    .locals 0

    .line 214
    invoke-virtual {p1}, Landroid/app/Dialog;->dismiss()V

    invoke-virtual {p2}, Landroid/widget/EditText;->getText()Landroid/text/Editable;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-direct {p0, p1}, Lcom/exvius/local/BugReportActivity;->prepare(Ljava/lang/String;)V

    return-void
.end method

.method synthetic lambda$showStyledBugReportDialog$5$com-exvius-local-BugReportActivity(Landroid/content/DialogInterface;)V
    .locals 0

    .line 245
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method protected onActivityResult(IILandroid/content/Intent;)V
    .locals 1

    .line 331
    invoke-super {p0, p1, p2, p3}, Landroid/app/Activity;->onActivityResult(IILandroid/content/Intent;)V

    .line 332
    const/16 v0, 0x2cf

    if-eq p1, v0, :cond_0

    return-void

    .line 333
    :cond_0
    const/4 p1, -0x1

    if-ne p2, p1, :cond_2

    if-eqz p3, :cond_2

    invoke-virtual {p3}, Landroid/content/Intent;->getData()Landroid/net/Uri;

    move-result-object p1

    if-nez p1, :cond_1

    goto :goto_0

    .line 334
    :cond_1
    invoke-virtual {p3}, Landroid/content/Intent;->getData()Landroid/net/Uri;

    move-result-object p1

    .line 335
    iget-object p2, p0, Lcom/exvius/local/BugReportActivity;->report:Ljava/io/File;

    .line 336
    sget-object p3, Lcom/exvius/local/BugReportActivity;->worker:Ljava/util/concurrent/ExecutorService;

    new-instance v0, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda16;

    invoke-direct {v0, p0, p2, p1}, Lcom/exvius/local/BugReportActivity$$ExternalSyntheticLambda16;-><init>(Lcom/exvius/local/BugReportActivity;Ljava/io/File;Landroid/net/Uri;)V

    invoke-interface {p3, v0}, Ljava/util/concurrent/ExecutorService;->execute(Ljava/lang/Runnable;)V

    .line 344
    return-void

    .line 333
    :cond_2
    :goto_0
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    return-void
.end method

.method public onCreate(Landroid/os/Bundle;)V
    .locals 3

    .line 68
    invoke-super {p0, p1}, Landroid/app/Activity;->onCreate(Landroid/os/Bundle;)V

    .line 69
    invoke-static {p0}, Lcom/exvius/local/Diagnostics;->initialize(Landroid/content/Context;)V

    .line 70
    if-eqz p1, :cond_2

    .line 71
    const-string v0, "report"

    invoke-virtual {p1, v0}, Landroid/os/Bundle;->getString(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    .line 73
    :try_start_0
    invoke-static {p0}, Lcom/exvius/local/Diagnostics;->reports(Landroid/content/Context;)Ljava/io/File;

    move-result-object v1

    invoke-virtual {v1}, Ljava/io/File;->getCanonicalFile()Ljava/io/File;

    move-result-object v1

    .line 74
    if-nez v0, :cond_0

    const/4 v0, 0x0

    goto :goto_0

    :cond_0
    new-instance v2, Ljava/io/File;

    invoke-direct {v2, v0}, Ljava/io/File;-><init>(Ljava/lang/String;)V

    invoke-virtual {v2}, Ljava/io/File;->getCanonicalFile()Ljava/io/File;

    move-result-object v0

    .line 75
    :goto_0
    if-eqz v0, :cond_1

    invoke-virtual {v0}, Ljava/io/File;->getParentFile()Ljava/io/File;

    move-result-object v2

    invoke-virtual {v1, v2}, Ljava/io/File;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_1

    invoke-virtual {v0}, Ljava/io/File;->isFile()Z

    move-result v1

    if-eqz v1, :cond_1

    iput-object v0, p0, Lcom/exvius/local/BugReportActivity;->report:Ljava/io/File;
    :try_end_0
    .catch Ljava/io/IOException; {:try_start_0 .. :try_end_0} :catch_0

    goto :goto_1

    .line 76
    :catch_0
    move-exception v0

    :cond_1
    :goto_1
    nop

    .line 78
    :cond_2
    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->getIntent()Landroid/content/Intent;

    move-result-object v0

    const-string v1, "com.exvius.local.ERROR_DESCRIPTION"

    invoke-virtual {v0, v1}, Landroid/content/Intent;->getStringExtra(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    .line 79
    if-nez v0, :cond_3

    .line 80
    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->showStyledBugReportDialog()V

    goto :goto_2

    .line 81
    :cond_3
    if-nez p1, :cond_4

    .line 82
    invoke-direct {p0, v0}, Lcom/exvius/local/BugReportActivity;->prepare(Ljava/lang/String;)V

    goto :goto_2

    .line 84
    :cond_4
    const-string v1, "emailOpened"

    invoke-virtual {p1, v1}, Landroid/os/Bundle;->getBoolean(Ljava/lang/String;)Z

    move-result p1

    iput-boolean p1, p0, Lcom/exvius/local/BugReportActivity;->emailOpened:Z

    .line 85
    iget-boolean p1, p0, Lcom/exvius/local/BugReportActivity;->emailOpened:Z

    if-nez p1, :cond_6

    .line 86
    iget-object p1, p0, Lcom/exvius/local/BugReportActivity;->report:Ljava/io/File;

    if-nez p1, :cond_5

    invoke-direct {p0, v0}, Lcom/exvius/local/BugReportActivity;->prepare(Ljava/lang/String;)V

    goto :goto_2

    .line 87
    :cond_5
    invoke-direct {p0}, Lcom/exvius/local/BugReportActivity;->saveChoice()V

    .line 90
    :cond_6
    :goto_2
    return-void
.end method

.method protected onResume()V
    .locals 1

    .line 350
    invoke-super {p0}, Landroid/app/Activity;->onResume()V

    iget-boolean v0, p0, Lcom/exvius/local/BugReportActivity;->emailOpened:Z

    if-eqz v0, :cond_0

    invoke-virtual {p0}, Lcom/exvius/local/BugReportActivity;->finish()V

    :cond_0
    return-void
.end method

.method protected onSaveInstanceState(Landroid/os/Bundle;)V
    .locals 2

    .line 352
    invoke-super {p0, p1}, Landroid/app/Activity;->onSaveInstanceState(Landroid/os/Bundle;)V

    .line 353
    iget-object v0, p0, Lcom/exvius/local/BugReportActivity;->report:Ljava/io/File;

    if-eqz v0, :cond_0

    iget-object v0, p0, Lcom/exvius/local/BugReportActivity;->report:Ljava/io/File;

    invoke-virtual {v0}, Ljava/io/File;->getAbsolutePath()Ljava/lang/String;

    move-result-object v0

    const-string v1, "report"

    invoke-virtual {p1, v1, v0}, Landroid/os/Bundle;->putString(Ljava/lang/String;Ljava/lang/String;)V

    .line 354
    :cond_0
    const-string v0, "emailOpened"

    iget-boolean v1, p0, Lcom/exvius/local/BugReportActivity;->emailOpened:Z

    invoke-virtual {p1, v0, v1}, Landroid/os/Bundle;->putBoolean(Ljava/lang/String;Z)V

    .line 355
    return-void
.end method
