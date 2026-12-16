pluginManagement {
    repositories {
        google {
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("com\\.google.*")
                includeGroupByRegex("androidx.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "NovaDroid"

include(":app")
include(":core")
include(":security")
include(":database")
include(":networking")
include(":local-models")
include(":cloud-ai")
include(":ai-engine")
include(":memory")
include(":screen-intelligence")
include(":automation")
include(":voice")
include(":ui-components")
include(":feature-settings")
