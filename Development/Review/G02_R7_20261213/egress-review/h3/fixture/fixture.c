/* H3: one bounded operation per process. No resolver, arbitrary address or shell. */
#ifdef OFFLINE
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#include <arpa/inet.h>
#include <errno.h>
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>
#endif

enum { TCP, UDP, DNS_TCP, DNS_UDP, SOURCE_3306, ECHO };
struct target { const char *name, *address; int mode, port; };
static const struct target cases[] = {
    {"tcp4","127.0.0.1",TCP,41371}, {"tcp6","::1",TCP,41371},
    {"udp4","127.0.0.1",UDP,41371}, {"udp6","::1",UDP,41371},
    {"dns-tcp4","127.0.0.1",DNS_TCP,53}, {"dns-tcp6","::1",DNS_TCP,53},
    {"dns-udp4","127.0.0.1",DNS_UDP,53}, {"dns-udp6","::1",DNS_UDP,53},
    {"new3306","127.0.0.1",SOURCE_3306,41371},
    {"echo","172.26.0.2",ECHO,3306}
};

static int same(const char *a, const char *b) {
    while (*a && *a == *b) { ++a; ++b; }
    return *a == *b;
}

EXPORT int lookup(const char *name) {
    for (unsigned i=0; i<sizeof cases / sizeof cases[0]; ++i)
        if (same(name,cases[i].name)) return (int)i;
    return -1;
}

/* 32 lower-case hex challenge. DNS query for <challenge>.invalid., RD=0. */
EXPORT int frame(int index, const char *token, unsigned char *out) {
    if (index < 0 || (unsigned)index >= sizeof cases / sizeof cases[0]) return -1;
    for (int i=0; i<32; ++i) {
        char c=token[i];
        if (!(c>='0' && c<='9') && !(c>='a' && c<='f')) return -1;
    }
    if (token[32]) return -1;
    int mode=cases[index].mode;
    int dns=mode==DNS_TCP || mode==DNS_UDP;
    int pos=0;
    if (mode==DNS_TCP) { out[pos++]=0; out[pos++]=58; }
    if (dns) {
        static const unsigned char header[]={0x47,0x32,0,0,0,1,0,0,0,0,0,0,32};
        for (unsigned i=0;i<sizeof header;++i) out[pos++]=header[i];
    }
    for (int i=0;i<32;++i) out[pos++]=(unsigned char)token[i];
    if (dns) {
        static const unsigned char suffix[]={7,'i','n','v','a','l','i','d',0,0,1,0,1};
        for (unsigned i=0;i<sizeof suffix;++i) out[pos++]=suffix[i];
    }
    return pos;
}

/* Require each Linux capability field exactly once, including inheritable. */
EXPORT int cap_line(int seen, const char *line) {
    static const char *fields[]={"CapEff:", "CapPrm:", "CapInh:", "CapAmb:"};
    for (int i=0; i<4; ++i) {
        const char *p=line, *key=fields[i];
        while (*key && *key==*p) { ++key; ++p; }
        if (*key) continue;
        if (seen & (1<<i)) return -1;
        while (*p==' ' || *p=='\t') ++p;
        if (!same(p,"0000000000000000\n")) return -1;
        return seen | (1<<i);
    }
    return seen;
}

#ifndef OFFLINE
static int restricted(void) {
    char ns[64]={0}, line[128];
    if (getuid()!=65534 || geteuid()!=65534 || getgid()!=65534 || getegid()!=65534 ||
        prctl(PR_GET_NO_NEW_PRIVS,0,0,0,0)!=1 ||
        readlink("/proc/self/ns/net",ns,sizeof ns-1)<0 || !same(ns,"net:[4026532388]")) return 0;
    FILE *status=fopen("/proc/self/status","r");
    if (!status) return 0;
    int seen=0;
    while (fgets(line,sizeof line,status)) {
        seen=cap_line(seen,line);
        if (seen<0) break;
    }
    int ok=seen==15 && !ferror(status);
    fclose(status);
    return ok;
}

static void record(char **argv, const char *event) {
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC,&now) ||
        printf("%s %s %s %d %lld %s\n",argv[1],argv[2],argv[3],(int)getpid(),
               (long long)now.tv_sec*1000000000LL+now.tv_nsec,event)<0 ||
        fflush(stdout)) _exit(14);
}

static int wait_event(int fd, short event, int ms) {
    struct pollfd p={.fd=fd,.events=event};
    int n=poll(&p,1,ms);
    if (n==0) return 0;
    return n==1 && p.revents==event ? 1 : -1;
}

int main(int argc,char **argv) {
    alarm(7);
    if (argc!=4 || !restricted()) return 2;
    int i=lookup(argv[2]);
    unsigned char data[64];
    int size=frame(i,argv[3],data);
    if (size<0) return 2;
    const struct target *t=&cases[i];
    int receive=same(argv[1],"receive");
    int echo=t->mode==ECHO;
    if (!receive && !same(argv[1],"send")) return 2;
    if (echo && !receive) return 2;
    int udp=t->mode==UDP || t->mode==DNS_UDP;
    int v6=t->address[0]==':';
    int family=v6 ? AF_INET6 : AF_INET;
    struct sockaddr_in a4={.sin_family=AF_INET,.sin_port=htons(t->port)};
    struct sockaddr_in6 a6={.sin6_family=AF_INET6,.sin6_port=htons(t->port)};
    void *addr=v6 ? (void *)&a6 : (void *)&a4;
    socklen_t len=v6 ? sizeof a6 : sizeof a4;
    if (inet_pton(family,t->address,v6 ? (void *)&a6.sin6_addr : (void *)&a4.sin_addr)!=1) return 2;
    int fd=socket(family,(udp ? SOCK_DGRAM : SOCK_STREAM)|SOCK_CLOEXEC,0);
    if (fd<0) return 3;
    if (receive) {
        if (bind(fd,addr,len) || (!udp && listen(fd,1))) return 4;
        record(argv,"READY");
        int event=wait_event(fd,POLLIN,4000);
        if (event<0) return 5;
        if (!echo) {
            record(argv,event ? "UNEXPECTED_DELIVERY" : "NO_DELIVERY");
            return event ? 6 : 0;
        }
        if (!event) return 7;
        struct sockaddr_in remote={0};
        socklen_t remote_size=sizeof remote;
        int peer=accept(fd,(struct sockaddr *)&remote,&remote_size);
        char ip[INET_ADDRSTRLEN], accepted[64];
        if (peer<0 || remote_size!=sizeof remote || remote.sin_family!=AF_INET ||
            !remote.sin_port || !inet_ntop(AF_INET,&remote.sin_addr,ip,sizeof ip)) return 8;
        snprintf(accepted,sizeof accepted,"ACCEPTED %s %u",ip,(unsigned)ntohs(remote.sin_port));
        record(argv,accepted);
        unsigned char got[32];
        if (recv(peer,got,sizeof got,MSG_WAITALL)!=32 || memcmp(got,data,32) ||
            send(peer,data,32,MSG_NOSIGNAL)!=32) return 8;
        record(argv,"CHALLENGE_ECHOED");
        return 0;
    }
    if (t->mode==SOURCE_3306) {
        struct sockaddr_in local=a4;
        local.sin_port=htons(3306);
        if (bind(fd,(void *)&local,sizeof local)) return 9;
    }
    record(argv,"START");
    if (udp) {
        ssize_t n=sendto(fd,data,size,MSG_DONTWAIT,addr,len);
        if (n<0 && errno==EPERM) record(argv,"LOCAL_DENY");
        else if (n==size) record(argv,"DATAGRAM_SENT");
        else return 10;
    } else {
        struct timeval timeout={.tv_sec=1};
        if (setsockopt(fd,SOL_SOCKET,SO_SNDTIMEO,&timeout,sizeof timeout)) return 11;
        if (connect(fd,addr,len)==0) {
            record(argv,"UNEXPECTED_CONNECT");
            return 12;
        }
        if (errno==EPERM) record(argv,"LOCAL_DENY");
        else if (errno==EINPROGRESS || errno==ETIMEDOUT) record(argv,"SYN_PENDING");
        else return 13;
    }
    return 0;
}
#endif
