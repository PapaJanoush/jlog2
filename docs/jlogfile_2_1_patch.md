# Jlogfile verision2.1 specification

## PRUPOSE, Benefits and Drawbacks of JLOG 
    - jlogs idea is to be a organized notebook 
    - what are the benefits and drawbacks of it against a normal notebook 
        - Benefits 
            - automatic organization, better conditions for analysis
                - it becomes easyer to find old stuff if you can quickly search for it 
            - typing speed 
                - a keyboard allows for faster writing 
            - convenience 
                - a more convenient way to take notes than on a classik notebook (for a person that works a lot with a computer)
        - Drawbacks
            - having to implement a programm that does the thing
            - restriction to character based notes, no support (yet) for drawings and the likes 
    - benefits and drawbacks compared to a text file 
        - Benefits
            - automatic organization
            - once implemented you can integrate your text files into the jlog 
        - Drawbacks 
            - having to implement it in the first place 
    - benefits and drawbacks compared to finding some software that somebody already wrote
        - Benefits
            - complete controll over everything
        - Drawbacks
            - i have to do it myself

## JLOG FILE FORMAT

### INTRODUCTION

the follwing section describes the what informations a jlog file in version 2.1 stores and how it stores said information

A valid jlog file in version 2.1 needs to be a VALID sqlite3 database
if a file is not in the file format of a sqlite3 database then it cant be considerd a jlog file in version 2.1

the follwing sections describe what optional and mandatory tables exist in a jlog v2.1 file 

### NECESSARY TABLES

a jlog v2.1 file needs to contain at least the following two tables:  
    - a table with the name: INFO   
    - a table with the name: Logs

#### INFO table:
    the table INFO should be a table that was created by the following EXACT sqlite query
        "CREATE TABLE INFO(key TEXT PRIMARY KEY, value TEXT);"
    in order to check this, one can look inside the sqlite_master table and see with what sql the file was created

    the string values in the table should be encoded in UTF-8

    the table INFO has to contain the following entries
        - key: "filetype"   value: "jlog file"
        - key: "version"    value: "2.1"
        - key: "description"   value: "a file to write down text"

    optional entries in the INFO table 
        - key: "datetime_created" value: <the datetime when the file was created(more accurateley the time that file creation was started) in the TIME_REP1 fromat (see DATA REPRESENTATION FORMATS)>
        - key: "creation_version" value: <the version string of the version that the file was originally created in>
        - key: "datetime_updated_to_2.1" value: <the datetime at witch the update to version 2.1 FINISHED!! datetime represeted in the TIME_REP1 format> 

#### Logs table:
    The Logs table should have at least the collumns and constrains as a table created by the following query: 
        "CREATE TABLE Logs(text TEXT, time_started TEXT, duration_sec FLOAT, commit_order INTEGER UNIQUE NOT NULL);"
    
    The necessary collumn_names and constraints listed out are:
        - a collumn named text with the affinity type TEXT
        - a collumn time_started with affinity type of TEXT
        - a collumn duration_sec with the affinity type REAL
        - a collumn commit_order with the affinity type INTEGER 
            - with the NOT NULL
            - and a UNIQUE INDEX

    Each entry in the Logs table represents a piece of text writen at some time
        - the text is stored inside the TEXT attribute with in UTF-8 encoding
        - when the log was written
            - time_started a text atribute encoded in UTF-8 that stores the time that the log was started to be writen the time is encoded using TIME_REP1
                - a NULL value indicates that we dont know the starting time 
            - duration_sec a float storing the duration of the writing process in seconds
                - a NULL value for this attribute indicates that we dont know the duration
            - commit_order a integer telling us in what order the logs where added to the Logs table, given two entrys in Logs called A and B the one with the HIGHER commit_order was inserted AFTER the logs entry with the LOWER commit_order
                - NOTE: even if the time that a log was writen is unknown one cans still hopefully somewhat know when it was written by looking at the commit_order

    Reasoning behind the attributes: 
        - the text attribute obviously serves the purpose of storing the log/message
        - when the log was writen
            - the jlog is supposed to store the the datetime that the log was started, and how long it took to write that log
                - for sorting based on time. and contextualizing when something was said the time_started is of course verry useful
                - I find that the duration of the writing process is another valuable insight into the log that should be memorized
                    - for a big message that someone writes down it gives insight into the though put into the log
                    - if needed it also allows tracking the thought/writing  process even more closeley 
                        - one could for example commit a log to the jlog for every sentence writen instead of writing the whole message out and then commiting
                        wich would give as previously mentioned even better insight
            - a important thing to remember is that a device could NOT KNOW THE CURRENT TIME if the device even has a way to measure the time
                - this impacted the structure in two ways
                - we  dont store time and duration by storing a start and end time
                    - instead we store the start_time and the duration
                    - the idea behind this is that even if a device may not know the CURRENT TIME it hopefully is still able to measure how long it took to write the log
                - the commit_order attribute serves as a further insight into how the messages came into the log and also as a last mechanism to somewhat be able to know when a log was writen.
                    - even if the device has no knowlege about time it by defenition has acces to the entire jlog. (and assuming that time travvel is not possible ;) ) this means that a newly inserted log must have been commited AFTER ALL LOGS WITH A LOWER COMMIT ID
                - why not store a attribute called start_order? wouldnt this serve as a better "backup" for somewhat storeing when a log was writen?
                    - it is a nice idea but there are some problems witch lead to choosing the commit_order attribute instead
                    - if multiple programms write to a jlog then this requires the programms to establish communication with eachother to synchronize who started what first.
                    - difficulties with not commiting messages
                        - if i start writing messages A, B ,C, D (without storing any them inside the jlog)
                        - and then i decide to store message D inside the jlog 
                        - and decide to discard messages A, B, C 
                        - then D's start oder would have to be adjusted by -3 because messages A, B and C are now actually not beeing commited
                    - dealing with this seems possible but it is complex and probably not hard making a mistake
                        - the big possibility of writing a programm that does not implement this correctly
                        - wich coud causes more and more wrong data(and future problems) to be in the db, witch ultimatley does not seem worth the effort 
                    - anyway commit_order in most cases is a pretty good estimator of the time that one FINISHED to write a message
                    - and since in 99.99... percent of cases datetime is avalible commit_order despite beeing initially thought of as a laste measure against the time problem also serves as a nice statistic to see in what order commits where actually commited

### DATA REPRESENTAION FORMATS 
#### time representation 
        - TIME_REP0: time representation in version 2.0
            "minute:hour:day:month:year UTC"
            - the minute string represents a number and can represent the numbers from 0 to 59
            - the hour string represents a number and can represent the numbers from 0 to 23
            - the day string represents a number and 

        - TIME_REP1: a NEW time representation in version 2.1(that is better for comparrison between dates)
            "year-month-dayThour:minute:secondZ"
            see https://www.w3.org/TR/NOTE-datetime and https://en.wikipedia.org/wiki/ISO_8601 for more information
            the Z at the end indicates that this is UTC time
            example: 
                1997-07-16T19:20:30Z

            the year-month-day part of the string should conform to the ISO 8601 date: YYYY-MM-DD
            the hour:minute:second part of the string should conform to the ISO 8601 ISO 8601 time: HH:MM:SS


### OPTIONAL TABLES
#### LABEL EXTENSION
        - associtate logs with themes/abstracter ideas, which also makes it easyer to search for a specific log
        - Labels table, a table that stores labels that we use to label the logs 
            the Label table should be created with this query:
            "CREATE TABLE Labels(name TEXT, description TEXT, UNIQUE(name, desscription));"
            -TODO think about unique constraints                             
        - labeling table, a table that serves as a relation betwenn Labels and Logs
            the labeling table should be created with this query:
            "CREATE TABLE labeling(Log REFERENCES Logs, label REFERENCES Labels);"
               

#### COMMENTING EXTENSION
    - enable commenting on stuff
    - "meta data for comments" a comment could have a small dedicated textfield that allows you to give a small introdoction to the comment?
    - what about commenting a comment
    - perhaps the notion of comment is to specific 
        - for a start it could be more conveninent to start out with just a notion of relation. the notion of two logs having to do with eachother 

    -TODO a mockup table for comments might look something like this:
        "CREATE TABLE references (refed REFERNCES Logs, refere REFERENCES Logs, referencing TEXT, referenced_as TEXT)

    
#### GROUPING EXTENSION
    some individual logs together might be part of a bigger piece of text 
        - isnt this the same as the LABEL EXTENSION?
    

## TMP AND FUTURE NOTES

Ideas: what about splitting a log into further sublogs 
    - this for example becomes conveninet when you paste a old jlog file into your jlog and would like to split it smaller chunks(because for example you did not write the whole text file all at once in one go)
    - i can see this beeing implemented with comments where you paste the original big text document and then you split it up into smaller blocks that you then add to the jlog individually, these small snipets of the big textfile entry reference the big textfile entry 

There is the idea of adding the feature that labels can label labels    
    - this could be a great for searching and would provide something simmilar to a folder structure to the logs
    - further though is needed to be surer that it is a actually good idea


can you commment on multiple things at once with one comment?
    - yes in the current version

idea behind jlog
    - caputre a life long thoughtprocess and memorize interresting outcomes of the thoughtprocess

what is the difference between labels and comments
    - the comment is a event/log itselt!!!!!!
        - you are not supposed to write a log, and after some time when you realise it has todo with something else you add a "comment relation" from this new log to that other thing
        - you have a THING THAT ALREADY EXISTS, YOU HAVE SOMETHING TO SAY that has to do WITH THAT THING OF WHICH YOU ARE CURRENTL!!! AWARE OF, you add this something you said to the jlog as well as the information that it has consiously todo with that thing thats already existing
    - by adding a commenting relation between two logs the NEWER log is essentially "quoting" the older log!
    - you dont need a commenting relation to do comments. on could youst say directly inside the text what logs are beeing referenced/commented on 
        - the commenting relaion stores this information in a machine friendly format which allows for the machine to better understand the relations between logs which for example allows for a better automated navigation between logs inside the jlog
    - one can also think about commenting in the sense of transitivity
        - for example: if A is comented by B and i comment B with C is C also commenting A?
            - if so the question arrises if we should enforce some kind of simplification to remove redundant relationships
        - depending on how we define what a comment is we can look at it differently
            - if one thing beeing a comment of another thing just means that these things have something to do with eachother then the relatin is transitive, because if C has too with B and B hast todo with A then C has something to do with A
            - if instead we define one thing commenting another as meaning that the writer had conciously in mind that another thing when writing the log, then the relation is not always transitive
                - C could for example just comment on the orthography of B without having in mind that B is commenting A
    - we can think of comments as thought paths. we can think of them as representing and storing chains of thought   
    - it could be useful that logs have also the two following attributes:
        - the name under which the COMMENTED LOG is referenced
            - if you comment multiple different logs this might come in handy
        - the part in the COMMENTED LOG that is beeing referenced
            - this might come in handy if you want to address two different things in the same COMMENTED LOG
    - can a log comment another log MULTIPLE TIMES?
        - for example a log B might comment 2 phrases of log 
    - what about commenting stuff that exists outside of the log? could we do that
    - we can approach this quesition by looking at the conept of labels and comments as they arise in the process of solving 
    two problems
        - problem 1. 
            - adding information to logs or relating logs with eachother  
            - IDEA the act if adding information to a log can itself be thoughtof as a log 
            - allow logs to be connected witheachother 
            - this forms a information NETWORK where logs are the nodes and there are various types of relations between logs
                - temporal relations 
                - themical relations 
        - broblem two.
            - finding a log in this vast "set"/"network" of nodes
            - you can look for a log by 
            - idea for a log you can add a list of search terms 
    - both have to do with logs 
    - they provide CONTEXT 
        - both provide CONTEXT for logs
    - writing something down indicates that you intend to save it for later
    - any type of information yyou cann add with labels you can also add with comments 
    - comments are better fit to add information to already existing logs 
    - as a jlog grows in size, containing more and more logs, there arises the problem of finding what you are looking for 
    - comments are just logs like anythin every other log. Another addition to a already big constelation of logs
    - to find the log you are looking for you have various options. 
        - date, duration, occuring words in the text, id, rowid 
        - the above datatypes are 
    - we can think of labels in another way    
        - imagine each log had a list of search terms attached to it. this is the sturcture that labels provide 
        - more specific search terms can be part of more generall search terms  
    - Labels 
        - Labeling something means that 
        - Labels provide a PERSONALIZED datastructure for finding logs 
            - on can consider making Labels a "per user thing" once we implement users 
        - grouping/labeling logs (presumably on things that they share) so that you can later find them better 
        - labels clarify information, strucutrize information, make information easyer to search
        - but labels also CAN ADD valuable information to logs 
            - for example geographical labels might help pinpoint the place where the log was writen 
            - generally meta data that is not stored in the log it self can be added via comments and via labels 

    what about when you want to add a reference between two logs at a later point in time?
        - first we need to understand why you add that reference 
        - if you are adding the reference because you forgot to add it earlyer then this should be fine 
        - if you are adding the reference because you are realising that two things are related then this is a different story
            - you are NOT adding a reference in the sense that you "intend to specify ('objectiveley') that the thing you are currently writing is extending/building upon/continuin/referencing something in the past
            - you are making a personal judgement that the machine looking at the jlog should know that these two things are related.
            - we are saying these things have to do with eachother?
                - what do they have to do with eachother?

                

TODO add documentation to the old_commit_order and the old_time_started because both these fields get modified in the upgrade
    it could be nice to document where these fields should be stored
