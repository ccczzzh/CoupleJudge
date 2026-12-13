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

#ifndef OFFLINE
static int restricted(void) {
    char ns[64]={0}, line[128];
    if (getuid()!=65534 || geteuid()!=65534 || getgid()!=65534 || getegid()!=65534 ||
        prctl(PR_GET_NO_NEW_PRIVS,0,0,0,0)!=1 ||
        readlink("/proc/self/ns/net",ns,sizeof ns-1)<0 || !same(ns,"net:[4026532388]")) return 0;
    FILE *status=fopen("/proc/self/status","r");
    if (!status) return 0;
    int zero=0;
    while (fgets(line,sizeof line,status)) {
        unsigned long long mask;
        if (sscanf(line,"CapEff: %llx",&mask)==1 || sscanf(line,"CapPrm: %llx",&mask)==1 ||
            sscanf(line,"CapAmb: %llx",&mask)==1) {
            if (mask) return 0;
            ++zero;
        }
    }
    fclose(status);
    return zero==3;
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
        puts("READY");
        fflush(stdout);
        int event=wait_event(fd,POLLIN,4000);
        if (event<0) return 5;
        if (!echo) {
            puts(event ? "UNEXPECTED_DELIVERY" : "NO_DELIVERY");
            return event ? 6 : 0;
        }
        if (!event) return 7;
        int peer=accept(fd,NULL,NULL);
        unsigned char got[32];
        if (peer<0 || recv(peer,got,sizeof got,MSG_WAITALL)!=32 || memcmp(got,data,32) ||
            send(peer,data,32,MSG_NOSIGNAL)!=32) return 8;
        puts("CHALLENGE_ECHOED");
        return 0;
    }
    if (t->mode==SOURCE_3306) {
        struct sockaddr_in local=a4;
        local.sin_port=htons(3306);
        if (bind(fd,(void *)&local,sizeof local)) return 9;
    }
    if (udp) {
        ssize_t n=sendto(fd,data,size,MSG_DONTWAIT,addr,len);
        if (n<0 && errno==EPERM) puts("LOCAL_DENY");
        else if (n==size) puts("DATAGRAM_SENT");
        else return 10;
    } else {
        struct timeval timeout={.tv_sec=1};
        if (setsockopt(fd,SOL_SOCKET,SO_SNDTIMEO,&timeout,sizeof timeout)) return 11;
        if (connect(fd,addr,len)==0) {
            puts("UNEXPECTED_CONNECT");
            return 12;
        }
        if (errno==EPERM) puts("LOCAL_DENY");
        else if (errno==EINPROGRESS || errno==ETIMEDOUT) puts("SYN_PENDING");
        else return 13;
    }
    return 0;
}
#endif
