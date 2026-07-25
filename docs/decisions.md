# Decisions

This page collects the decisions that are now obvious about this app.

1. The database is created is the OS-designated space and not inside the app itself. This is because installed apps often live in the read only locations, so there might be some permissions problems (**write permissions**); **Per user isolation**: on a shared laptop each Windows user has its own AppData, so each person gets their own database in a standard location. If the app folder is replaced on updates, data in the AppData is untouched, hence the database survives to reinstalls.

