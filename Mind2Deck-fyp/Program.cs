using Microsoft.EntityFrameworkCore;
using Microsoft.AspNetCore.Identity;
using FYPProject.Data;
using FYPProject.Models;
using FYPProject.Services;
using FYPProject.Interfaces;  // Agar koi interface ho
using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using System;
using System.IO;

var builder = WebApplication.CreateBuilder(args);

// ================= SERVICES =================

// MVC + Razor Pages
builder.Services.AddControllersWithViews();
builder.Services.AddRazorPages();

// ✅ Database Context (SQLite) - Unified database for Identity and application data
builder.Services.AddDbContext<ApplicationDbContext>(options =>
    options.UseSqlite(builder.Configuration.GetConnectionString("DefaultConnection"),
        sqlOptions => sqlOptions.CommandTimeout(30))    // Reduced timeout for faster response
);

// Optional: SQL Server contexts (commented out if not needed; uncomment if required)
// builder.Services.AddDbContext<MyDbContext>(options =>
//     options.UseSqlServer(builder.Configuration.GetConnectionString("MyConnectionString"),
//         sqlOptions => sqlOptions.CommandTimeout(300)));
// builder.Services.AddDbContext<MyIdentityContext>(options =>
//     options.UseSqlServer(builder.Configuration.GetConnectionString("MyConnectionString"),
//         sqlOptions => sqlOptions.CommandTimeout(300)));

// ================= IDENTITY (using ApplicationDbContext) =================

builder.Services.AddIdentity<ApplicationUser, IdentityRole>(options =>
{
    // Password settings from both systems (combine)
    options.SignIn.RequireConfirmedAccount = false;          // from system 1
    options.Password.RequireDigit = true;                    // both
    options.Password.RequiredLength = 6;                     // both
    options.Password.RequireNonAlphanumeric = false;         // both
    options.Password.RequireUppercase = true;                 // from system 2 (stronger)
    options.Password.RequireLowercase = true;                 // from system 2
    options.User.RequireUniqueEmail = true;                   // from system 2
    options.Lockout.DefaultLockoutTimeSpan = TimeSpan.FromMinutes(5);   // from system 1
    options.Lockout.MaxFailedAccessAttempts = 5;              // from system 1
})
.AddEntityFrameworkStores<ApplicationDbContext>()            // Use SQLite context
.AddDefaultTokenProviders();

// ================= GOOGLE AUTHENTICATION =================

builder.Services.AddAuthentication()
    .AddGoogle(options =>
    {
        options.ClientId = builder.Configuration["GoogleAuth:ClientId"] ?? "";
        options.ClientSecret = builder.Configuration["GoogleAuth:ClientSecret"] ?? "";
        options.SaveTokens = true;
    });

// ================= COOKIE CONFIGURATION =================

builder.Services.ConfigureApplicationCookie(options =>
{
    options.Cookie.SameSite = SameSiteMode.Lax;
    options.Cookie.SecurePolicy = CookieSecurePolicy.Always;
    options.LoginPath = "/Account/Login";
    options.LogoutPath = "/Account/Logout";
});

// ================= SESSION =================

builder.Services.AddSession(options =>
{
    options.IdleTimeout = TimeSpan.FromMinutes(30);
    options.Cookie.HttpOnly = true;
    options.Cookie.IsEssential = true;
    options.Cookie.SecurePolicy = CookieSecurePolicy.Always;    // from system 1
});

// ================= CUSTOM SERVICES =================

// From system 1
builder.Services.AddScoped<AdminSeederService>();
builder.Services.AddScoped<IExportService, ExportService>();

// From system 2
builder.Services.AddScoped<IPptGenerationService, PptGenerationService>();

// ⭐ SmolLM3-3B Text Generation Service (Python backend)
// Uses HTTP calls to Python backend running on localhost:5000
// Use HuggingFaceTextGenerationService for text generation
builder.Services.AddScoped<ITextGenerationService, HuggingFaceTextGenerationService>();

// HTTP Client for Image Generation (Hugging Face Stable Diffusion via Python backend)
builder.Services.AddHttpClient<HuggingFaceImageGenerationService>();
builder.Services.AddScoped<IImageGenerationService, HuggingFaceImageGenerationService>();

// HTTP Client for Video Generation
builder.Services.AddHttpClient<VideoGenerationService>();
builder.Services.AddScoped<VideoGenerationService>();

// 🔄 Using HuggingFaceImageGenerationService instead (above) - no need for FalAIImageService
// builder.Services.AddHttpClient<FalAIImageService>();
// builder.Services.AddScoped<FalAIImageService>();

// ================= ADDITIONAL MIDDLEWARE SERVICES =================

builder.Services.AddAuthorization();
builder.Services.AddResponseCompression(options =>
{
    options.EnableForHttps = true;   // from system 1
});

// Filter Entity Framework logs (from system 2) - Reduce logging overhead
builder.Logging.ClearProviders();  // Disable all logging providers
if (!builder.Environment.IsDevelopment())
{
    builder.Logging.AddFilter("Microsoft.EntityFrameworkCore.Database.Command", LogLevel.Error);
    builder.Logging.AddFilter("Microsoft.EntityFrameworkCore", LogLevel.Error);
    builder.Logging.AddFilter("Microsoft.AspNetCore", LogLevel.Error);
}

var app = builder.Build();

// ================= DATABASE SEEDING & SETUP =================

// Skip seeding in development for faster startup (uncomment if needed)
// Uncomment the section below only when you need to seed data
/*
using (var scope = app.Services.CreateScope())
{
    var services = scope.ServiceProvider;
    try
    {
        var context = services.GetRequiredService<ApplicationDbContext>();
        context.Database.EnsureCreated();   // Create database if not exists

        var seeder = services.GetRequiredService<AdminSeederService>();
        seeder.SeedAdminUser().GetAwaiter().GetResult();

        Console.WriteLine("✅ Database ready");
    }
    catch (Exception ex)
    {
        Console.WriteLine($"❌ Seeding error: {ex.Message}");
    }
}
*/

// Fast database initialization - skip migrations on startup
if (app.Environment.IsDevelopment())
{
    // Only ensure created, don't run migrations
    _ = Task.Run(async () =>
    {
        await Task.Delay(100); // Async, non-blocking
        using (var scope = app.Services.CreateScope())
        {
            var services = scope.ServiceProvider;
            try
            {
                var context = services.GetRequiredService<ApplicationDbContext>();
                await context.Database.MigrateAsync();
            }
            catch { /* Silent fail */ }
        }
    });
}
else
{
    // Production: ensure migrations are applied
    using (var scope = app.Services.CreateScope())
    {
        var services = scope.ServiceProvider;
        try
        {
            var context = services.GetRequiredService<ApplicationDbContext>();
            context.Database.Migrate();
        }
        catch { /* Silent fail */ }
    }
}

// ================= PIPELINE CONFIGURATION =================

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Home/Error");
    app.UseHsts();
    app.UseHttpsRedirection();  // Only for production
}
else
{
    // Development: disable exception middleware for faster startup
    app.UseDeveloperExceptionPage();
}

app.UseStaticFiles(new StaticFileOptions
{
    OnPrepareResponse = ctx => ctx.Context.Response.Headers.Append("Cache-Control", "public,max-age=3600")
});

app.UseRouting();

app.UseSession();           // Session before authentication

app.UseAuthentication();    // Auth middleware
app.UseAuthorization();

app.MapControllerRoute(
    name: "default",
    pattern: "{controller=Home}/{action=Index}/{id?}");

app.MapRazorPages();

// ================= CREATE REQUIRED FOLDERS =================

var webRoot = app.Environment.WebRootPath ?? Path.Combine(Directory.GetCurrentDirectory(), "wwwroot");
Directory.CreateDirectory(Path.Combine(webRoot, "Presentations"));
Directory.CreateDirectory(Path.Combine(webRoot, "GeneratedImages"));
Directory.CreateDirectory(Path.Combine(webRoot, "generated-videos"));
// hi 

app.Run();