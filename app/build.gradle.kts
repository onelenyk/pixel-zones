import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
}

val keystoreProps = Properties().apply {
    val file = rootProject.file("keystore.properties")
    if (file.exists()) file.inputStream().use { load(it) }
}
val hasReleaseKey = !keystoreProps.isEmpty

android {
    // Watch Face Format bundles are resource-only: there is no Kotlin/Java code in this module.
    enableKotlin = false

    namespace = "com.pixel.watchface"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.pixel.watchface"
        // Watch Face Format v2 is supported from Wear OS 5 (API 34) onwards.
        minSdk = 34
        targetSdk = 34
        versionCode = 1
        versionName = "1.0.0"
    }

    flavorDimensions += "period"
    productFlavors {
        create("auto") { dimension = "period" }
        create("morning") { dimension = "period"; applicationIdSuffix = ".morning" }
        create("noon") { dimension = "period"; applicationIdSuffix = ".noon" }
        create("evening") { dimension = "period"; applicationIdSuffix = ".evening" }
        create("night") { dimension = "period"; applicationIdSuffix = ".night" }
    }

    signingConfigs {
        if (hasReleaseKey) {
            create("release") {
                storeFile = rootProject.file(keystoreProps.getProperty("storeFile"))
                storePassword = keystoreProps.getProperty("storePassword")
                keyAlias = keystoreProps.getProperty("keyAlias")
                keyPassword = keystoreProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        debug {
            isMinifyEnabled = true
        }
        release {
            isMinifyEnabled = true
            // Never shrink resources: the watch face renderer loads them by name at runtime.
            isShrinkResources = false
            signingConfig = if (hasReleaseKey) signingConfigs.getByName("release")
                            else signingConfigs.getByName("debug")
        }
    }
}
